"""Background jobs. Run with: uv run arq worker.main.WorkerSettings"""

import logging

from arq.connections import RedisSettings

from core.config import get_settings
from core.db import dispose_engine
from core.rag.ingest import ingest_text

log = logging.getLogger("worker")


async def ingest_document(ctx: dict, text: str, source: str) -> int:
    count = await ingest_text(text, source)
    log.info("ingested %s chunks from %s", count, source)
    return count


async def shutdown(ctx: dict) -> None:
    await dispose_engine()


class WorkerSettings:
    functions = [ingest_document]
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_tries = 3
    job_timeout = 600
