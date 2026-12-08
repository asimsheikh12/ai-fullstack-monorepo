from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from app import main
from core.graphs.agent import build_agent_graph


@pytest.fixture
def client(monkeypatch):
    """App wired to a fake model, no tools, no Redis, so tests need no keys or services."""

    @asynccontextmanager
    async def fake_resources(app):
        model = GenericFakeChatModel(messages=iter([AIMessage("hello from the fake model")] * 10))
        app.state.graph = build_agent_graph(model, tools=[], checkpointer=InMemorySaver())
        app.state.queue = None
        yield

    monkeypatch.setattr(main, "lifespan_resources", fake_resources)
    with TestClient(main.create_app()) as c:
        yield c
