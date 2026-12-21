"""Classificação das movimentações de investimento da Pluggy.

A API informa apenas BUY, SELL, TAX, TRANSFER, INTEREST e AMORTIZATION. INTEREST reúne
dividendos, JCP, aluguéis de FII, juros e cupons; o detalhe só existe na descrição livre.
Quando ela não permite distinguir, o rendimento vira OTHER_INCOME em vez de um palpite.
Algumas instituições enviam rendimentos de FII como SELL sem quantidade; a descrição os identifica.
Aporte e retirada externos não existem na API: são derivados em ``cash_flows``.
"""
import re
import unicodedata

from ..models import InvestmentTransaction

Type = InvestmentTransaction.Type
Direction = InvestmentTransaction.Direction

INCOME_TYPES = (Type.DIVIDEND, Type.INTEREST, Type.COUPON, Type.OTHER_INCOME)

DIRECT_TYPES = {
    "BUY": Type.BUY,
    "SELL": Type.SELL,
    "TAX": Type.TAX,
    "TRANSFER": Type.INTERNAL_TRANSFER,
    "AMORTIZATION": Type.AMORTIZATION,
}

# JCP antes de dividendos e juros: "juros sobre capital próprio" é provento de ação.
INCOME_PATTERNS = (
    (r"\bcupo(m|ns)\b|\bcoupon", Type.COUPON),
    (r"\bjcp\b|juros s(/|obre) ?(o )?capital|\bdividend|\bprovento|\baluguel|\brendimentos? (de )?fii\b", Type.DIVIDEND),
    (r"\bjuros\b|\binterest\b", Type.INTEREST),
)


# Início da descrição, para não confundir com "Resgate com rendimentos" e afins.
INCOME_AS_SELL = re.compile(r"\s*(rendimentos?|dividendos?|proventos?|jcp|juros s(/|obre) ?(o )?capital)\b")


def _normalize(text):
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()


def classify_transaction(raw_type, description="", quantity=None):
    raw_type = str(raw_type or "").upper()
    if raw_type == "SELL" and not quantity and INCOME_AS_SELL.match(_normalize(description)):
        raw_type = "INTEREST"
    if raw_type in DIRECT_TYPES:
        if raw_type == "TAX" and re.search(r"\btaxa\b|\bcustodia\b|\bcorretagem\b|\bemolumento", _normalize(description)):
            return Type.FEE
        return DIRECT_TYPES[raw_type]
    if raw_type != "INTEREST":
        return Type.OTHER

    text = _normalize(description)
    for pattern, transaction_type in INCOME_PATTERNS:
        if re.search(pattern, text):
            return transaction_type
    return Type.OTHER_INCOME


def resolve_direction(raw_type, movement_type):
    """Usa movementType; sem ele, aplica o padrão documentado pela Pluggy para cada tipo."""
    if movement_type in (Direction.CREDIT, Direction.DEBIT):
        return movement_type
    raw_type = str(raw_type or "").upper()
    if raw_type == "BUY":
        return Direction.CREDIT
    if raw_type in ("SELL", "TAX", "TRANSFER", "INTEREST", "AMORTIZATION"):
        return Direction.DEBIT
    return ""
