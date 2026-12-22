"""Tarefas em segundo plano: Celery no Docker, Vercel Queues na nuvem.

As tarefas continuam declaradas com ``@shared_task`` e disparadas com ``.delay()``. Com
``JOB_BACKEND = "vercel"``, o envio vai para a fila da Vercel, que chama ``config.queue_worker``.
"""
import logging
import uuid

from celery import Task, current_app
from celery.exceptions import Retry
from django.conf import settings
from kombu.utils.json import dumps, loads

logger = logging.getLogger(__name__)

TOPIC = "jobs"


def publish(message, delay=None):
    from vercel.queue.sync import send

    send(TOPIC, message, delay=delay)


class QueuedTask(Task):
    """``delay`` e ``retry`` passam por aqui, então as duas formas de envio usam a mesma fila."""

    abstract = True

    def apply_async(self, args=None, kwargs=None, task_id=None, countdown=None, retries=0, **options):
        if getattr(settings, "JOB_BACKEND", "celery") != "vercel":
            return super().apply_async(
                args, kwargs, task_id=task_id, countdown=countdown, retries=retries, **options
            )
        task_id = task_id or str(uuid.uuid4())
        # O JSON do Celery preserva UUID e datas, que o JSON puro da fila recusaria.
        message = {
            "id": task_id,
            "task": self.name,
            "arguments": dumps([list(args or ()), dict(kwargs or {})]),
            "retries": retries or 0,
        }
        publish(message, delay=countdown or None)
        return self.AsyncResult(task_id)


def run_job(message):
    """Executa uma mensagem da fila com o mesmo controle de tentativas do Celery."""
    from django.db import InterfaceError, OperationalError

    current_app.loader.import_default_modules()
    task = current_app.tasks[message["task"]]
    args, kwargs = loads(message["arguments"])
    task.push_request(
        id=message["id"], args=args, kwargs=kwargs, retries=message["retries"],
        called_directly=False, is_eager=False,
    )
    try:
        task.run(*args, **kwargs)
    except Retry:
        pass  # A nova tentativa já está na fila, com o intervalo pedido pela tarefa.
    except (InterfaceError, OperationalError):
        raise  # Banco fora do ar: a própria fila entrega de novo.
    except Exception:
        logger.exception("Tarefa falhou task=%s id=%s", message["task"], message["id"])
    finally:
        task.pop_request()
