import json
import logging
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, HumanMessage
from langgraph.graph.state import CompiledStateGraph

from app.deps import get_graph
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    DoneEvent,
    ErrorEvent,
    TokenEvent,
    ToolEvent,
)
from core.tracing import trace_metadata

router = APIRouter(prefix="/chat", tags=["chat"])
log = logging.getLogger(__name__)

_EVENTS = (TokenEvent, ToolEvent, DoneEvent, ErrorEvent)
_STREAM_RESPONSES = {
    200: {
        "description": (
            "A `text/event-stream` of `token`, `tool`, `done` and `error` events. "
            "Each `data:` line is the JSON payload for its event type."
        ),
        "content": {
            "text/event-stream": {
                "schema": {
                    "oneOf": [{"$ref": f"#/components/schemas/{e.__name__}"} for e in _EVENTS]
                },
                "example": (
                    'event: token\ndata: {"text": "Hello"}\n\n'
                    'event: done\ndata: {"thread_id": "demo-thread-1"}\n\n'
                ),
            }
        },
    }
}
Graph = Annotated[CompiledStateGraph, Depends(get_graph)]


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "metadata": trace_metadata(thread_id)}


def _text(chunk: AIMessageChunk) -> str:
    """Pull plain text out of a chunk; providers return str or a list of content blocks."""
    if isinstance(chunk.content, str):
        return chunk.content
    return "".join(b.get("text", "") for b in chunk.content if isinstance(b, dict))


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest, graph: Graph) -> ChatResponse:
    """Send a message and wait for the full reply."""
    result = await graph.ainvoke({"messages": [HumanMessage(req.message)]}, _config(req.thread_id))
    return ChatResponse(thread_id=req.thread_id, answer=result["messages"][-1].text)


@router.post("/stream", response_class=StreamingResponse, responses=_STREAM_RESPONSES)
async def chat_stream(req: ChatRequest, graph: Graph) -> StreamingResponse:
    """Send a message and stream the reply as Server-Sent Events.

    Swagger UI shows the stream only after it ends. To watch tokens arrive, use
    `curl -N -X POST localhost:8000/api/v1/chat/stream -H 'content-type: application/json'
    -d '{"message": "hi"}'`.
    """

    async def events() -> AsyncIterator[str]:
        def sse(event: str, data: dict) -> str:
            return f"event: {event}\ndata: {json.dumps(data)}\n\n"

        try:
            async for msg, meta in graph.astream(
                {"messages": [HumanMessage(req.message)]},
                _config(req.thread_id),
                stream_mode="messages",
            ):
                if meta.get("langgraph_node") == "agent" and isinstance(msg, AIMessageChunk):
                    if text := _text(msg):
                        yield sse("token", TokenEvent(text=text).model_dump())
                    for call in msg.tool_call_chunks:
                        if call.get("name"):
                            yield sse("tool", ToolEvent(name=call["name"]).model_dump())
            yield sse("done", DoneEvent(thread_id=req.thread_id).model_dump())
        except Exception:  # end the stream with an error event instead of dropping it
            log.exception("chat stream failed (thread %s)", req.thread_id)
            message = "Something went wrong while generating the reply. Please try again."
            yield sse("error", ErrorEvent(message=message).model_dump())

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
