from django.core.management.base import BaseCommand
from django.db import transaction

from apps.banking.models import BankingConnection
from apps.investments.models import InvestmentTransaction
from apps.investments.services.cash_flows import rebuild_connection_cash_flows
from apps.investments.services.classification import classify_transaction


class Command(BaseCommand):
    help = "Reaplica a classificação às movimentações já gravadas e refaz os fluxos. Não consulta a Pluggy."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Só mostra quantas mudariam")

    def handle(self, *args, **options):
        total = 0
        connections = BankingConnection.objects.filter(investments__transactions__isnull=False).distinct()
        for connection_id in list(connections.values_list("id", flat=True)):
            with transaction.atomic():
                connection = BankingConnection.objects.select_for_update().get(pk=connection_id)
                changed = []
                for item in InvestmentTransaction.objects.filter(investment__connection=connection):
                    # Sem o payload original não há como reclassificar.
                    if not item.raw_data.get("type"):
                        continue
                    kind = classify_transaction(item.raw_data["type"], item.description, item.quantity)
                    if kind != item.transaction_type:
                        item.transaction_type = kind
                        changed.append(item)
                total += len(changed)
                if changed and not options["dry_run"]:
                    InvestmentTransaction.objects.bulk_update(changed, ["transaction_type"])
                    rebuild_connection_cash_flows(connection)
        verb = "seriam reclassificadas" if options["dry_run"] else "reclassificadas"
        self.stdout.write(self.style.SUCCESS(f"{total} movimentação(ões) {verb}."))
