"""Entry point for LangGraph Studio / `langgraph dev` (see langgraph.json at the repo root)."""

from core.graphs.agent import build_agent_graph
from core.llm import get_chat_model
from core.tools import DEFAULT_TOOLS
from core.tracing import get_tracing_callbacks

graph = build_agent_graph(get_chat_model(), DEFAULT_TOOLS, callbacks=get_tracing_callbacks())
