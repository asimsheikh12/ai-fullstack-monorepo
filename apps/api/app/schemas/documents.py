from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"source": "handbook.md", "text": "Our office is closed on Fridays."}]
        }
    )

    source: str = Field(min_length=1, max_length=500, description="Name or URL of the document")
    text: str = Field(min_length=1, description="Plain text to chunk, embed and make searchable.")


class IngestJob(BaseModel):
    job_id: str = Field(description="ID of the background ingestion job.")
    status: Literal["queued"] = Field(description="The job is queued for the worker.")
