"""App-lifetime resources (graph, checkpointer, queue, DB) and their FastAPI dependencies."""

from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from fastapi import FastAPI, Request
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.db import dispose_engine, session_scope
from core.graphs.agent import build_agent_graph
from core.llm import get_chat_model
from core.tools import DEFAULT_TOOLS
from core.tracing import get_tracing_callbacks, shutdown_tracing


@asynccontextmanager
async def lifespan_resources(app: FastAPI):
    settings = get_settings()
    async with AsyncExitStack() as stack:
        stack.push_async_callback(dispose_engine)
        if settings.checkpointer == "postgres":
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            checkpointer = await stack.enter_async_context(
                AsyncPostgresSaver.from_conn_string(settings.psycopg_url)
            )
            await checkpointer.setup()
        else:
            checkpointer = InMemorySaver()

        app.state.graph = build_agent_graph(
            get_chat_model(), DEFAULT_TOOLS, checkpointer, callbacks=get_tracing_callbacks()
        )
        stack.callback(shutdown_tracing)
        app.state.queue = await create_pool(RedisSettings.from_dsn(settings.redis_url))
        stack.push_async_callback(app.state.queue.aclose)
        yield


def get_graph(request: Request) -> CompiledStateGraph:
    return request.app.state.graph


def get_queue(request: Request) -> ArqRedis:
    return request.app.state.queue


async def get_session() -> AsyncIterator[AsyncSession]:
    """A DB session per request: commits if the handler succeeds, rolls back if it raises."""
    async for session in session_scope():
        yield session
