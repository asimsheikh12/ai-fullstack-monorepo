from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"message": "When is the office closed?", "thread_id": "demo-thread-1"}]
        }
    )

    message: str = Field(
        min_length=1, max_length=20_000, description="The user's message for this turn."
    )
    thread_id: str = Field(
        default_factory=lambda: str(uuid4()),
        description=(
            "Conversation ID. Send the same value on every turn to continue a conversation; "
            "omit it to start a new one."
        ),
    )


class ChatResponse(BaseModel):
    thread_id: str = Field(description="Conversation ID to send with the next turn.")
    answer: str = Field(description="The assistant's full reply.")


# Payloads of the Server-Sent Events from POST /api/v1/chat/stream. The SSE `event:` line
# carries the type; `data:` is one of these as JSON.
class TokenEvent(BaseModel):
    """`event: token`: the next piece of the reply text."""

    text: str


class ToolEvent(BaseModel):
    """`event: tool`: the agent started calling a tool."""

    name: str = Field(description="Tool name, e.g. search_documents.")


class DoneEvent(BaseModel):
    """`event: done`: the reply is complete. Always the last event of a successful stream."""

    thread_id: str


class ErrorEvent(BaseModel):
    """`event: error`: the turn failed. The stream ends after this event."""

    message: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
