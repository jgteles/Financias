from urllib.parse import parse_qs, urlparse

import requests
from django.conf import settings


class PluggyError(Exception):
    def __init__(self, message, status_code=None, code_description="", request_id="", retryable=False):
        super().__init__(message)
        self.status_code = status_code
        self.code_description = code_description
        self.request_id = request_id
        self.retryable = retryable


class PluggyTemporaryError(PluggyError):
    pass


class PluggyPermanentError(PluggyError):
    pass


class PluggyClient:
    def __init__(self):
        self.api_url = settings.PLUGGY_API_URL.rstrip("/")
        self.client_id = settings.PLUGGY_CLIENT_ID
        self.client_key = settings.PLUGGY_CLIENT_KEY
        self.timeout = 20
        self._api_key_value = None

    def _require_credentials(self):
        if not self.client_id or not self.client_key:
            raise PluggyPermanentError("Credenciais Pluggy não configuradas.", status_code=503)

    def _api_key(self):
        self._require_credentials()
        if self._api_key_value:
            return self._api_key_value
        response = requests.post(
            f"{self.api_url}/auth",
            json={"clientId": self.client_id, "clientSecret": self.client_key},
            timeout=self.timeout,
        )
        if not response.ok:
            retryable = response.status_code in (408, 429, 500, 502, 503)
            error_type = PluggyTemporaryError if retryable else PluggyPermanentError
            raise error_type("Não foi possível autenticar com a Pluggy.", status_code=response.status_code, retryable=retryable)
        api_key = response.json().get("apiKey")
        if not api_key:
            raise PluggyTemporaryError("A Pluggy não retornou uma chave de API.")
        self._api_key_value = api_key
        return api_key

    def _request(self, method, path, params=None, json=None):
        try:
            response = requests.request(
                method,
                f"{self.api_url}{path}",
                headers={"X-API-KEY": self._api_key()},
                params=params,
                json=json,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise PluggyTemporaryError("Falha de rede ao comunicar com a Pluggy.") from exc

        try:
            payload = response.json()
        except requests.JSONDecodeError:
            payload = {}

        if response.ok:
            return payload

        code_description = payload.get("codeDescription", "")
        request_id = response.headers.get("x-request-id", "")
        retryable = response.status_code in (408, 429, 500, 502, 503)
        error_type = PluggyTemporaryError if retryable else PluggyPermanentError
        raise error_type(
            "Falha temporária na Pluggy." if retryable else "Falha permanente na Pluggy.",
            status_code=response.status_code,
            code_description=code_description,
            request_id=request_id,
            retryable=retryable,
        )

    def create_connect_token(self, client_user_id):
        payload = self._request("POST", "/connect_token", json={"clientUserId": str(client_user_id)})
        token = payload.get("accessToken")
        if not token:
            raise PluggyTemporaryError("A Pluggy não retornou o connect token.")
        return token

    def get_item(self, item_id):
        return self._request("GET", f"/items/{item_id}")

    def get_accounts(self, item_id):
        accounts = []
        page = 1
        while True:
            payload = self._request("GET", "/accounts", params={"itemId": item_id, "pageSize": 500, "page": page})
            accounts.extend(payload.get("results", []))
            if page >= payload.get("totalPages", 1):
                return accounts
            page += 1

    def list_transactions(self, account_id, created_at_from=None, transaction_ids=None, next_query=None):
        params = {"accountId": account_id}
        if transaction_ids:
            params["ids"] = ",".join(transaction_ids[:500])
        elif created_at_from:
            params["createdAtFrom"] = created_at_from
        if next_query:
            parsed = parse_qs(urlparse(next_query).query if "?" in next_query else next_query)
            for key, values in parsed.items():
                params[key] = values[-1]
        return self._request("GET", "/v2/transactions", params=params)

    def _cursor_params(self, params, next_query):
        """Acrescenta os parâmetros do cursor devolvido em ``next`` (query string pronta)."""
        if next_query:
            parsed = parse_qs(urlparse(next_query).query if "?" in next_query else next_query)
            params.update({key: values[-1] for key, values in parsed.items()})
        return params

    def list_investments(self, item_id, next_query=None):
        return self._request("GET", "/v2/investments", params=self._cursor_params({"itemId": item_id}, next_query))

    def list_investment_transactions(self, investment_id, created_at_from=None, next_query=None):
        params = {"createdAtFrom": created_at_from} if created_at_from else {}
        return self._request(
            "GET", f"/v2/investments/{investment_id}/transactions", params=self._cursor_params(params, next_query)
        )

    def delete_item(self, item_id):
        try:
            response = requests.delete(
                f"{self.api_url}/items/{item_id}",
                headers={"X-API-KEY": self._api_key()},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise PluggyTemporaryError("Falha de rede ao desconectar a conta bancária.") from exc

        if response.status_code == 404:
            return
        if not response.ok:
            retryable = response.status_code in (408, 429, 500, 502, 503)
            error_type = PluggyTemporaryError if retryable else PluggyPermanentError
            raise error_type("Falha ao desconectar a conta bancária.", status_code=response.status_code, retryable=retryable)
