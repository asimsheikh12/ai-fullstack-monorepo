"""ORM models. After changing one, generate a migration: `pnpm db:revision "what changed"`."""

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from core.db.base import Base

# Must match the output size of EMBEDDING_MODEL (BAAI/bge-small-en-v1.5 gives 384).
# Changing the embedding model means a migration that changes this column and re-embeds.
EMBEDDING_DIM = 384


class DocumentChunk(Base):
    """A chunk of an uploaded document and its embedding.

    Laid out the way langchain-postgres's PGVectorStore expects, so the vector store reads and
    writes this table directly. `source` is a real column (not just JSON) for filtering.
    """

    __tablename__ = "document_chunks"

    langchain_id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=func.gen_random_uuid()
    )
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))
    source: Mapped[str | None] = mapped_column(Text, index=True)
    langchain_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # Approximate nearest-neighbour index for cosine distance, PGVectorStore's default.
        Index(
            "ix_document_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )
