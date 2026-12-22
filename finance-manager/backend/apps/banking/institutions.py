"""Nome do banco por trás de conexões feitas pelo MeuPluggy.

O MeuPluggy é um intermediário: a Pluggy informa "MeuPluggy" como instituição. O banco de verdade
só aparece nas contas, pelo código que inicia ``transferNumber`` ("077/0001/...") ou pelo nome.
"""
import re
import unicodedata

AGGREGATOR = "meupluggy"

# Códigos de compensação dos bancos mais comuns; os demais usam o nome informado na conta.
BANK_NAMES = {
    "001": "Banco do Brasil", "003": "Banco da Amazônia", "004": "Banco do Nordeste", "021": "Banestes",
    "033": "Santander", "037": "Banpará", "041": "Banrisul", "047": "Banese", "070": "BRB",
    "077": "Banco Inter", "085": "Ailos", "102": "XP Investimentos", "104": "Caixa", "136": "Unicred",
    "197": "Stone", "208": "BTG Pactual", "212": "Banco Original", "237": "Bradesco", "260": "Nubank",
    "290": "PagBank", "318": "Banco BMG", "323": "Mercado Pago", "336": "C6 Bank", "341": "Itaú",
    "348": "Banco XP", "380": "PicPay", "389": "Banco Mercantil", "403": "Cora", "422": "Banco Safra",
    "536": "Neon", "623": "Banco Pan", "633": "Banco Rendimento", "707": "Daycoval", "748": "Sicredi",
    "756": "Sicoob",
}
# "Conta Corrente", "Poupança"... descrevem o produto, não o banco.
GENERIC_NAME = re.compile(r"\b(conta|corrente|poupanca|pagamentos?|salario|digital|cartao|saldo|checking|savings|account)\b")
LOWERCASE_WORDS = {"da", "das", "de", "do", "dos", "e"}


def _plain(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower().strip()


def _readable(name):
    """"BANCO DO BRASIL" -> "Banco do Brasil". Nomes que já misturam maiúsculas ficam como estão."""
    name = " ".join(name.split())
    if not name.isupper():
        return name
    return " ".join(
        word.lower() if index and word.lower() in LOWERCASE_WORDS else word if len(word) <= 3 else word.capitalize()
        for index, word in enumerate(name.split())
    )


def bank_name(accounts):
    """Banco das contas (payload da Pluggy), ou "" quando não dá para saber."""
    names = []
    for account in accounts:
        if account.get("type") != "BANK":
            continue  # cartão traz o nome do produto ("GOLD")
        code = str((account.get("bankData") or {}).get("transferNumber") or "").split("/")[0].strip()
        name = account.get("name") or ""
        if code.zfill(3) in BANK_NAMES:
            names.append(BANK_NAMES[code.zfill(3)])
        elif name and not GENERIC_NAME.search(_plain(name)):
            names.append(_readable(name))
    return " / ".join(dict.fromkeys(names))[:255]


def resolve_institution_name(connector_name, accounts, current=""):
    if _plain(connector_name).replace(" ", "") != AGGREGATOR:
        return connector_name or current
    return bank_name(accounts) or current or connector_name
