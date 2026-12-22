"""Recebe as mensagens da Vercel Queues. A Vercel importa este módulo no build, sem abrir o banco."""
import asyncio

from vercel.queue import subscribe

from .jobs import TOPIC


def _run(message):
    import django
    from django.apps import apps
    from django.db import connections

    if not apps.ready:
        django.setup()
    from .jobs import run_job

    try:
        run_job(message)
    finally:
        connections.close_all()


@subscribe(topic=TOPIC, consumer_group="django", retry_after=60, max_attempts=5)
async def handle_job(message):
    # O ORM do Django não pode rodar dentro do event loop.
    await asyncio.to_thread(_run, message)
