"""Agendamentos na Vercel, que chama estes endereços com ``Authorization: Bearer <CRON_SECRET>``."""
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_GET

from apps.investments.tasks import capture_daily_snapshots, sync_all_investments

JOBS = {
    "sync-investments": sync_all_investments,
    "capture-snapshots": capture_daily_snapshots,
}


@require_GET
def run_cron(request, job):
    secret = settings.CRON_SECRET
    if not secret or not constant_time_compare(request.headers.get("Authorization", ""), f"Bearer {secret}"):
        return HttpResponse(status=401)
    if job not in JOBS:
        return HttpResponse(status=404)
    JOBS[job].delay()
    return JsonResponse({"queued": job}, status=202)
