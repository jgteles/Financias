"""Transferências em que as duas pontas estão cadastradas no site.

Nesse caso o dinheiro só mudou de lugar: não é gasto nem entrada. Quando a outra ponta é uma
conta de fora (por exemplo, onde o salário cai), a transferência conta normalmente.
"""
from datetime import timedelta
from decimal import Decimal

from apps.accounts.models import BankAccount

PLUGGY_CATEGORY = "Same person transfer"
# Mesmo nome mostrado no site (frontend/web/src/utils/categories.ts).
CUSTOM_CATEGORY = "Transferência entre suas contas"
# Reservas, como "cofrinhos": o dinheiro não sai da própria conta.
RESERVE_OPERATION = "TRANSFERENCIA_SALDO_RESERVADO"

MAX_INTERVAL = timedelta(days=1)
# O banco que recebe pode descontar uma tarifa; aí só vale se os horários forem quase iguais.
FEE_INTERVAL = timedelta(minutes=10)
MAX_FEE = Decimal("0.02")


def _is_own_transfer(transaction):
    if transaction.custom_category:
        return transaction.custom_category == CUSTOM_CATEGORY
    return transaction.category == PLUGGY_CATEGORY


def _other_bank_code(transaction):
    side = "payer" if transaction.type == "CREDIT" else "receiver"
    return str(((transaction.payment_data or {}).get(side) or {}).get("routingNumber") or "").zfill(3)


def _matches(debit, credit):
    if debit.account_id == credit.account_id:
        return False
    interval = abs(debit.date - credit.date)
    sent, received = abs(debit.amount), abs(credit.amount)
    if sent == received:
        return interval <= MAX_INTERVAL
    return interval <= FEE_INTERVAL and 0 < sent - received <= sent * MAX_FEE


def internal_transfer_ids(user, transactions):
    """Ids das movimentações de `transactions` que ficam fora dos totais do usuário."""
    own = [item for item in transactions.filter(category=PLUGGY_CATEGORY) if _is_own_transfer(item)]
    own += transactions.filter(custom_category=CUSTOM_CATEGORY).exclude(category=PLUGGY_CATEGORY)

    internal = {item.id for item in own if item.operation_type == RESERVE_OPERATION}

    bank_codes = {
        str((bank_data or {}).get("transferNumber") or "").split("/")[0].zfill(3)
        for bank_data in BankAccount.objects.filter(user=user)
        .exclude(connection__status="disconnected")
        .values_list("bank_data", flat=True)
    }
    # "000": o banco não informou o código, então quem decide é só o par.
    candidates = [
        item for item in own
        if item.id not in internal and _other_bank_code(item) in bank_codes | {"000"}
    ]
    debits = [item for item in candidates if item.type == "DEBIT"]
    credits = [item for item in candidates if item.type == "CREDIT"]
    pairs = [(debit, credit) for debit in debits for credit in credits if _matches(debit, credit)]
    # Cada movimentação entra em um par só, começando pelos horários mais próximos.
    for debit, credit in sorted(pairs, key=lambda pair: abs(pair[0].date - pair[1].date)):
        if debit.id not in internal and credit.id not in internal:
            internal |= {debit.id, credit.id}
    return internal
