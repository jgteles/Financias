"""Leitura dos extratos em Excel da Área do Investidor da B3 (negociação e movimentação).

Só interpreta o arquivo: não acessa o banco. O tipo de extrato é reconhecido pelos cabeçalhos.
"""
import hashlib
import re
import unicodedata
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

from ..models import InvestmentTransaction

Type = InvestmentTransaction.Type
Direction = InvestmentTransaction.Direction

MAX_UNCOMPRESSED = 60 * 1024 * 1024
HEADER_SEARCH_ROWS = 20

TRADES = "trades"
MOVEMENTS = "movements"
REQUIRED_COLUMNS = {
    TRADES: {"data do negocio", "tipo de movimentacao", "codigo de negociacao", "quantidade", "preco", "valor"},
    MOVEMENTS: {"entrada/saida", "data", "movimentacao", "produto", "quantidade", "valor da operacao"},
}

# Movimentação -> (tipo, sentido na B3, sentido na posição). Provento em dinheiro sai da posição (DEBIT).
MOVEMENT_TYPES = {
    "bonificacao em ativos": (Type.OTHER, "credito", Direction.CREDIT),
    "desdobro": (Type.OTHER, "credito", Direction.CREDIT),
    "fracao em ativos": (Type.OTHER, "debito", Direction.DEBIT),
    "leilao de fracao": (Type.OTHER_INCOME, "credito", Direction.DEBIT),
    "dividendo": (Type.DIVIDEND, "credito", Direction.DEBIT),
    "juros sobre capital proprio": (Type.DIVIDEND, "credito", Direction.DEBIT),
    "rendimento": (Type.OTHER_INCOME, "credito", Direction.DEBIT),
    "amortizacao": (Type.AMORTIZATION, "credito", Direction.DEBIT),
}
TICKER = re.compile(r"^[A-Z][A-Z0-9]{3}\d{1,2}$")


class StatementError(ValueError):
    """Arquivo que não pode ser lido; a mensagem é exibida ao usuário."""


@dataclass(frozen=True)
class Row:
    external_id: str
    code: str
    institution: str
    trade_date: date
    transaction_type: str
    direction: str
    quantity: Decimal | None
    unit_value: Decimal | None
    amount: Decimal | None
    description: str


@dataclass
class Statement:
    kind: str
    rows: list = field(default_factory=list)
    ignored: Counter = field(default_factory=Counter)  # {motivo: linhas}


def normalize(value):
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return " ".join(text.lower().split())


def parse_number(value, places):
    """Aceita número do Excel ou texto brasileiro ("R$ 1.234,56"). Ausente ou "-" vira None."""
    if value is None or isinstance(value, (bool, datetime)):
        return None
    text = str(value)
    if isinstance(value, str):
        text = re.sub(r"[R$\s]", "", text)
        if "," in text:
            text = text.replace(".", "").replace(",", ".")
    try:
        number = Decimal(text)
        return number.quantize(Decimal(1).scaleb(-places)) if number.is_finite() else None
    except InvalidOperation:
        return None


def parse_day(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value or "").strip()[:10], "%d/%m/%Y").date()
    except ValueError:
        return None


def parse_code(value):
    """Código de "CMIG4F" (fracionário) ou "CMIG4 - CIA ENERGETICA"; sem ticker, devolve o nome."""
    text = " ".join(str(value or "").split())
    code = text.split(" - ")[0].strip().upper()
    if code.endswith("F") and TICKER.match(code[:-1]):
        code = code[:-1]
    return code if TICKER.match(code) else text[:64]


def find_table(workbook):
    for sheet in workbook.worksheets:
        lines = sheet.iter_rows(values_only=True)
        for _, line in zip(range(HEADER_SEARCH_ROWS), lines):
            header = [normalize(cell) for cell in line]
            for kind, required in REQUIRED_COLUMNS.items():
                if required <= set(header):
                    return kind, header, lines
    raise StatementError(
        "Não reconheci as colunas deste arquivo. Envie o extrato de Negociação ou de Movimentação "
        "baixado em Excel na Área do Investidor da B3."
    )


def open_workbook(file):
    try:
        with zipfile.ZipFile(file) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_UNCOMPRESSED:
                raise StatementError("O arquivo é grande demais. Exporte um período menor.")
        file.seek(0)
        # read_only confia na dimensão gravada na planilha, que pode vir errada.
        return load_workbook(file, data_only=True)
    except StatementError:
        raise
    except Exception as exc:  # o openpyxl propaga erros variados para arquivos corrompidos
        raise StatementError("Não foi possível abrir o arquivo. Envie a planilha .xlsx original da B3.") from exc


def read_trade(cells):
    kind = {"compra": Type.BUY, "venda": Type.SELL}.get(normalize(cells["tipo de movimentacao"]))
    if kind is None:
        return "Negociação sem indicação de compra ou venda"
    quantity, price = parse_number(cells["quantidade"], 10), parse_number(cells["preco"], 10)
    amount = parse_number(cells["valor"], 2)
    if amount is None and quantity and price:
        amount = (quantity * price).quantize(Decimal("0.01"))
    if not quantity or amount is None:
        return "Negociação sem quantidade ou valor"
    direction = Direction.CREDIT if kind == Type.BUY else Direction.DEBIT
    label = "Compra" if kind == Type.BUY else "Venda"
    return kind, direction, abs(quantity), price, abs(amount), label


def read_movement(cells):
    label = " ".join(str(cells["movimentacao"] or "Sem descrição").split())
    rule = MOVEMENT_TYPES.get(normalize(label))
    if normalize(label) == "transferencia - liquidacao":
        return "Transferência - Liquidação (compras e vendas vêm do extrato de Negociação)"
    if rule is None or normalize(cells["entrada/saida"]) != rule[1]:
        return label
    kind, _, direction = rule
    quantity, amount = parse_number(cells["quantidade"], 10), parse_number(cells["valor da operacao"], 2)
    if kind == Type.OTHER:
        # Muda só a quantidade. O valor atribuído pela empresa não é dinheiro aplicado.
        return (kind, direction, abs(quantity), None, None, label) if quantity else f"{label} sem quantidade"
    if not amount:
        return f"{label} sem valor"
    return kind, direction, quantity, parse_number(cells.get("preco unitario"), 10), abs(amount), label


def read_statement(file):
    kind, header, lines = find_table(open_workbook(file))
    day_column, code_column, read = (
        ("data do negocio", "codigo de negociacao", read_trade) if kind == TRADES
        else ("data", "produto", read_movement)
    )
    statement, repeated = Statement(kind), Counter()
    for line in lines:
        cells = {name: cell for name, cell in zip(header, line) if name}
        if not any(cell not in (None, "") for cell in cells.values()):
            continue
        day = parse_day(cells[day_column])
        if day is None:
            statement.ignored["Linha sem data válida"] += 1
            continue
        parsed = read(cells)
        if isinstance(parsed, str):
            statement.ignored[parsed] += 1
            continue
        transaction_type, direction, quantity, unit_value, amount, label = parsed
        code, institution = parse_code(cells[code_column]), " ".join(str(cells.get("instituicao") or "").split())
        # Operações idênticas no mesmo dia existem: a ordem de repetição as distingue, e reenviar
        # o mesmo período gera os mesmos identificadores.
        identity = (kind, day, normalize(cells[code_column]), institution, label, quantity, unit_value, amount)
        repeated[identity] += 1
        digest = hashlib.sha256("|".join(map(str, (*identity, repeated[identity]))).encode()).hexdigest()
        statement.rows.append(Row(
            digest, code, institution, day, transaction_type, direction, quantity, unit_value, amount, label,
        ))
    return statement
