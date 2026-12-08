"""A tool-calling agent built as an explicit LangGraph so nodes are easy to extend.

START -> agent -> (tool calls?) -> tools -> agent ... -> END
"""

import logging
from collections.abc import Sequence

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from core.prompts import load_prompt

log = logging.getLogger(__name__)


def _tool_error(exc: Exception) -> str:
    """Let the model answer when a tool fails, without showing it internal error details."""
    log.exception("tool call failed", exc_info=exc)
    return f"The tool failed ({type(exc).__name__}). Tell the user it is unavailable right now."


def build_agent_graph(
    model: BaseChatModel,
    tools: Sequence[BaseTool] = (),
    checkpointer: BaseCheckpointSaver | None = None,
    system_prompt: str | None = None,
    name: str = "chat-agent",
    callbacks: Sequence[BaseCallbackHandler] = (),
) -> CompiledStateGraph:
    """Build the agent. `name` labels its runs in traces; `callbacks` (e.g. tracing) are
    attached to every run of the graph."""
    system = SystemMessage(system_prompt or load_prompt("agent_system"))
    llm = model.bind_tools(list(tools)) if tools else model

    async def agent(state: MessagesState) -> dict:
        response = await llm.ainvoke([system, *state["messages"]])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_edge(START, "agent")

    if tools:
        graph.add_node("tools", ToolNode(list(tools), handle_tool_errors=_tool_error))
        graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
        graph.add_edge("tools", "agent")
    else:
        graph.add_edge("agent", END)

    compiled = graph.compile(checkpointer=checkpointer, name=name)
    return compiled.with_config(callbacks=list(callbacks)) if callbacks else compiled
