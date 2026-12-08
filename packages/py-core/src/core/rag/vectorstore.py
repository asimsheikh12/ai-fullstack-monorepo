"""Vector search over the `document_chunks` table, which Alembic migrations create."""

import asyncio

from langchain_postgres import PGEngine, PGVectorStore

from core.db import EMBEDDING_DIM, DocumentChunk, get_engine
from core.llm import get_embeddings

_store: PGVectorStore | None = None
_lock = asyncio.Lock()


async def get_vectorstore() -> PGVectorStore:
    """The process-wide vector store, created on first use on the shared async engine."""
    global _store
    if _store is None:
        async with _lock:
            if _store is None:
                embeddings = get_embeddings()
                dim = len(await embeddings.aembed_query("dimension check"))
                if dim != EMBEDDING_DIM:
                    raise RuntimeError(
                        f"EMBEDDING_MODEL produces {dim}-dim vectors but document_chunks.embedding"
                        f" is {EMBEDDING_DIM}-dim. Change EMBEDDING_DIM and add a migration."
                    )
                try:
                    _store = await PGVectorStore.create(
                        PGEngine.from_engine(get_engine()),
                        table_name=DocumentChunk.__tablename__,
                        embedding_service=embeddings,
                        metadata_columns=["source"],
                    )
                except ValueError as exc:  # raised when the table or its columns are missing
                    raise RuntimeError(
                        f"{DocumentChunk.__tablename__} is missing or out of date ({exc}). "
                        "Run the migrations: `make migrate` or `pnpm db:migrate`."
                    ) from exc
    return _store
