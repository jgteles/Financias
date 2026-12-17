import requests
from django.conf import settings


class PluggyError(Exception):
    pass


class PluggyClient:
    def __init__(self):
        self.api_url = settings.PLUGGY_API_URL.rstrip("/")
        self.client_id = settings.PLUGGY_CLIENT_ID
        self.client_key = settings.PLUGGY_CLIENT_KEY
        self.timeout = 20

    def _require_credentials(self):
        if not self.client_id or not self.client_key:
            raise PluggyError("Credenciais Pluggy não configuradas.")

    def _api_key(self):
        self._require_credentials()
        response = requests.post(
            f"{self.api_url}/auth",
            json={"clientId": self.client_id, "clientSecret": self.client_key},
            timeout=self.timeout,
        )
        if not response.ok:
            raise PluggyError("Não foi possível autenticar com a Pluggy.")
        api_key = response.json().get("apiKey")
        if not api_key:
            raise PluggyError("A Pluggy não retornou uma chave de API.")
        return api_key

    def create_connect_token(self, client_user_id):
        response = requests.post(
            f"{self.api_url}/connect_token",
            json={"clientUserId": str(client_user_id)},
            headers={"X-API-KEY": self._api_key()},
            timeout=self.timeout,
        )
        if not response.ok:
            raise PluggyError("Não foi possível criar o connect token.")
        token = response.json().get("accessToken")
        if not token:
            raise PluggyError("A Pluggy não retornou o connect token.")
        return token

    def get_item(self, item_id):
        response = requests.get(
            f"{self.api_url}/items/{item_id}",
            headers={"X-API-KEY": self._api_key()},
            timeout=self.timeout,
        )
        if not response.ok:
            raise PluggyError("Não foi possível consultar a conexão bancária.")
        return response.json()

    def delete_item(self, item_id):
        response = requests.delete(
            f"{self.api_url}/items/{item_id}",
            headers={"X-API-KEY": self._api_key()},
            timeout=self.timeout,
        )
        if not response.ok and response.status_code != 404:
            raise PluggyError("Não foi possível desconectar a conta bancária.")
