import json
from unittest.mock import patch

from django.core.cache import cache
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APITestCase

from apps.banking.models import BankingConnection
from apps.banking.services import PluggyTemporaryError
from apps.banking.tasks import delete_pluggy_transactions, sync_banking_connection
from apps.users.models import User
from apps.users.throttles import AuthEmailThrottle, AuthIPThrottle

from .db_security import close_public_api
from .jobs import run_job


@override_settings(JOB_BACKEND="vercel")
class VercelJobTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(email="fila@example.com", username="fila", password="SenhaSegura123!")
        self.connection = BankingConnection.objects.create(user=user, item_id="item-fila", institution_name="Banco")

    def test_delay_publishes_json_and_keeps_argument_types(self):
        with patch("config.jobs.publish") as publish:
            sync_banking_connection.delay(self.connection.id)
        message = json.loads(json.dumps(publish.call_args.args[0]))
        with patch.object(sync_banking_connection._get_current_object(), "run") as run:
            run_job(message)
        self.assertEqual(run.call_args.args[-1], self.connection.id)

    def test_temporary_failure_is_republished_with_delay_and_count(self):
        with patch("config.jobs.publish") as publish:
            sync_banking_connection.delay(self.connection.id)
            message = publish.call_args.args[0]
            error = PluggyTemporaryError("limite", status_code=429)
            with patch("apps.banking.tasks.PluggyClient.get_item", side_effect=error):
                run_job(message)
                retry = publish.call_args
                self.assertEqual(retry.kwargs["delay"], 120)
                self.assertEqual(retry.args[0]["retries"], 1)

                publish.reset_mock()
                with self.assertLogs("config.jobs", "ERROR"):
                    run_job({**message, "retries": sync_banking_connection.max_retries})
                publish.assert_not_called()

    def test_unexpected_error_is_not_redelivered(self):
        with patch("config.jobs.publish") as publish:
            delete_pluggy_transactions.delay(["x"])
        with patch("apps.banking.tasks.BankTransaction.objects.filter", side_effect=ValueError), \
                self.assertLogs("config.jobs", "ERROR"):
            run_job(publish.call_args.args[0])


class QueueWorkerTests(SimpleTestCase):
    databases = "__all__"

    def test_message_goes_through_the_vercel_library(self):
        import asyncio
        import threading

        from vercel.queue.embedded import embedded_queue_service

        from . import queue_worker

        received, done = [], threading.Event()

        def fake_run(message):
            received.append(message)
            done.set()

        async def scenario():
            async with embedded_queue_service() as service:
                client = service.get_async_client()
                await client.send(queue_worker.TOPIC, {"id": "1"})
                poller = asyncio.create_task(client.poll_and_handle(queue_worker.handle_job, interval=0.05))
                await asyncio.to_thread(done.wait, 10)
                poller.cancel()
                await asyncio.gather(poller, return_exceptions=True)

        with patch.object(queue_worker, "_run", fake_run):
            asyncio.run(scenario())
        self.assertEqual(received, [{"id": "1"}])


class CronTests(APITestCase):
    url = "/api/v1/internal/cron/sync-investments/"

    def test_closed_without_configured_secret(self):
        self.assertEqual(self.client.get(self.url, headers={"Authorization": "Bearer "}).status_code, 401)

    @override_settings(CRON_SECRET="segredo-do-agendador")
    def test_requires_the_secret(self):
        with patch("config.cron.sync_all_investments.delay") as delay:
            self.assertEqual(self.client.get(self.url).status_code, 401)
            self.assertEqual(self.client.get(self.url, headers={"Authorization": "Bearer errado"}).status_code, 401)
            delay.assert_not_called()
            response = self.client.get(self.url, headers={"Authorization": "Bearer segredo-do-agendador"})
        self.assertEqual(response.status_code, 202)
        delay.assert_called_once_with()


class PublicAccessTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def register(self, email):
        return self.client.post("/api/v1/auth/register/", {
            "email": email, "username": email.split("@")[0], "password": "OutraSenhaSegura123!",
        }, format="json")

    @override_settings(SIGNUP_ALLOWED_EMAILS=["convidada@example.com"])
    def test_only_invited_emails_can_register(self):
        response = self.register("estranho@example.com")
        self.assertEqual(response.status_code, 403)
        self.assertIn("convidados", response.data["error"]["message"])
        self.assertFalse(User.objects.filter(email="estranho@example.com").exists())
        self.assertEqual(self.register("Convidada@example.com").status_code, 201)

    def login(self, email, ip="10.0.0.1"):
        return self.client.post(
            "/api/v1/auth/login/", {"email": email, "password": "errada"}, format="json", REMOTE_ADDR=ip,
        )

    def test_login_attempts_are_limited_by_email_and_by_ip(self):
        rates = {"auth_ip": "4/hour", "auth_email": "2/hour"}
        with patch.object(AuthIPThrottle, "THROTTLE_RATES", rates), patch.object(AuthEmailThrottle, "THROTTLE_RATES", rates):
            self.assertEqual([self.login("a@example.com", f"10.0.1.{i}").status_code for i in range(3)], [400, 400, 429])
            self.assertEqual([self.login(f"u{i}@example.com").status_code for i in range(5)], [400] * 4 + [429])

    @override_settings(PLUGGY_WEBHOOK_SECRET="", PLUGGY_WEBHOOK_REQUIRE_SIGNATURE=True)
    def test_unsigned_webhook_is_refused(self):
        response = self.client.post("/api/v1/banking/webhooks/pluggy/", {"event": "item/deleted"}, format="json")
        self.assertEqual(response.status_code, 401)


class SupabaseSecurityTests(TestCase):
    def test_public_api_roles_cannot_read_the_tables(self):
        if connection.vendor != "postgresql":
            self.skipTest("Só no PostgreSQL")
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = 'anon'")
            if cursor.fetchone():
                self.skipTest("O papel anon já existe neste servidor")
            cursor.execute("CREATE ROLE anon")  # Desfeito com a transação do teste.
            cursor.execute("GRANT ALL ON ALL TABLES IN SCHEMA public TO anon")
            close_public_api(None, "default")
            cursor.execute(
                "SELECT count(*) FILTER (WHERE has_table_privilege('anon', c.oid, 'SELECT')), "
                "count(*) FILTER (WHERE NOT c.relrowsecurity), count(*) FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'r'"
            )
            readable, unprotected, total = cursor.fetchone()
        self.assertEqual((readable, unprotected), (0, 0))
        self.assertGreater(total, 0)
        self.assertEqual(User.objects.count(), 0)  # O dono continua lendo.
