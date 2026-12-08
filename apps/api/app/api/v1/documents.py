from typing import Annotated

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, HTTPException, status

from app.deps import get_queue
from app.schemas.documents import DocumentIn, IngestJob

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "",
    response_model=IngestJob,
    status_code=status.HTTP_202_ACCEPTED,
    responses={status.HTTP_409_CONFLICT: {"description": "The same job is already queued."}},
)
async def ingest_document(
    doc: DocumentIn, queue: Annotated[ArqRedis, Depends(get_queue)]
) -> IngestJob:
    """Queue a document for chunking and embedding by the worker."""
    job = await queue.enqueue_job("ingest_document", doc.text, doc.source)
    if job is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Duplicate job")
    return IngestJob(job_id=job.job_id, status="queued")
