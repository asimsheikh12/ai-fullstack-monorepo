from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.routing import APIRoute
from pydantic.json_schema import models_json_schema

from app.api.v1 import chat, documents, health
from app.deps import lifespan_resources
from app.middleware.logging import RequestLoggingMiddleware
from app.schemas.chat import DoneEvent, ErrorEvent, TokenEvent, ToolEvent
from core.config import get_settings

DESCRIPTION = """
Backend for the chat app: a LangGraph agent with document search (RAG).

* **chat**: send a message and get the reply, whole or streamed as Server-Sent Events.
  Reuse `thread_id` across turns to keep the conversation.
* **documents**: queue text for the worker to chunk and embed, so the agent's
  `search_documents` tool can find it.
"""

TAGS = [
    {"name": "chat", "description": "Talk to the agent."},
    {"name": "documents", "description": "Add documents the agent can search."},
    {"name": "health", "description": "Liveness check for load balancers and uptime monitors."},
]

# Not used as request or response models, so FastAPI would leave them out of the schema.
SSE_EVENT_MODELS = (TokenEvent, ToolEvent, DoneEvent, ErrorEvent)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with lifespan_resources(app):
        yield


def _operation_id(route: APIRoute) -> str:
    """Readable operation IDs (`chat-chat_stream`) instead of FastAPI's path-based default."""
    return f"{route.tags[0]}-{route.name}" if route.tags else route.name


def _build_openapi(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
    )
    _, defs = models_json_schema(
        [(m, "validation") for m in SSE_EVENT_MODELS],
        ref_template="#/components/schemas/{model}",
    )
    schema.setdefault("components", {}).setdefault("schemas", {}).update(defs["$defs"])
    app.openapi_schema = schema
    return schema


def create_app() -> FastAPI:
    settings = get_settings()
    docs = settings.enable_docs
    app = FastAPI(
        title="AI Monorepo API",
        version="0.1.0",
        description=DESCRIPTION,
        openapi_tags=TAGS,
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
        generate_unique_id_function=_operation_id,
        lifespan=lifespan,
    )
    app.openapi = lambda: _build_openapi(app)  # type: ignore[method-assign]

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    return app


app = create_app()
