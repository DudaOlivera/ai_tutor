"""
Fila Redis com RQ para processamento assíncrono de mensagens.
"""
import logging

from redis import Redis
from rq import Queue

from app.config import get_settings

logger = logging.getLogger(__name__)


def get_redis_connection() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def get_queue() -> Queue:
    settings = get_settings()
    conn = get_redis_connection()
    return Queue(settings.rq_queue_name, connection=conn)


def enqueue_message(phone: str, text: str, name: str | None = None) -> str:
    """
    Coloca mensagem na fila para o worker processar.
    Retorna o job_id.
    """
    from app.worker import process_incoming_message

    queue = get_queue()
    job = queue.enqueue(
        process_incoming_message,
        phone,
        text,
        name,
        job_timeout="5m",
        result_ttl=3600,
        failure_ttl=86400,
    )
    logger.info("Mensagem enfileirada: job_id=%s phone=%s", job.id, phone)
    return job.id
