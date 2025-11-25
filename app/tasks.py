import logging
import os
from pathlib import Path

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from app import analyzer, storage

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL")
if not REDIS_URL:
    raise RuntimeError("REDIS_URL обязателен для работы очереди задач.")

broker = RedisBroker(url=REDIS_URL)
dramatiq.set_broker(broker)


@dramatiq.actor(max_retries=0)
def process_file(job_id: str, upload_path: str) -> None:
    storage.write_status(job_id, "running")
    try:
        summary = analyzer.analyze_file(
            Path(upload_path),
            storage.job_dir(job_id),
        )
        storage.write_status(job_id, "completed", payload={"result": summary})
    except Exception as exc:
        logger.exception("Ошибка обработки файла %s", upload_path)
        storage.write_status(job_id, "failed", error=str(exc))
        raise


def enqueue_job(job_id: str, upload_path: Path) -> str:
    process_file.send(job_id, str(upload_path))
    return "queued"
