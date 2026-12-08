from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage

from core.config import Settings
from core.graphs.agent import build_agent_graph
from core.tracing import get_tracing_callbacks, trace_metadata


class Recorder(BaseCallbackHandler):
    def __init__(self) -> None:
        self.llm_starts = 0
        self.metadata: list[dict] = []

    def on_chat_model_start(self, serialized, messages, *, metadata=None, **kwargs) -> None:
        self.llm_starts += 1
        self.metadata.append(metadata or {})


async def test_graph_callbacks_see_every_model_call():
    recorder = Recorder()
    model = GenericFakeChatModel(messages=iter([AIMessage("hi")]))
    graph = build_agent_graph(model, callbacks=[recorder])

    await graph.ainvoke({"messages": [HumanMessage("hello")]}, {"metadata": trace_metadata("t1")})

    assert recorder.llm_starts == 1
    assert recorder.metadata[0]["langfuse_session_id"] == "t1"


def test_tracing_off_without_keys(monkeypatch):
    monkeypatch.setattr("core.tracing.get_settings", lambda: Settings(_env_file=None))
    get_tracing_callbacks.cache_clear()
    try:
        assert get_tracing_callbacks() == []
    finally:
        get_tracing_callbacks.cache_clear()
