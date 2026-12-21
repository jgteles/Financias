from django.core.management.base import BaseCommand

from apps.investments.tasks import capture_daily_snapshots


class Command(BaseCommand):
    help = "Registra o snapshot de hoje das carteiras. Dias passados não podem ser recriados."

    def add_arguments(self, parser):
        parser.add_argument("--user-id", type=int, help="Limita a execução a um usuário")

    def handle(self, *args, **options):
        captured = capture_daily_snapshots(options["user_id"])
        self.stdout.write(self.style.SUCCESS(f"{captured} snapshot(s) registrado(s)."))
