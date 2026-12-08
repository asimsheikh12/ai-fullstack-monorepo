from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from core.graphs.agent import build_agent_graph


class ToolCallingFake(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):  # the fake ignores tools; it replays its script
        return self


@tool
async def broken_search(query: str) -> str:
    """Always fails, like search does when the database is down."""
    raise ConnectionError("connection to db.internal:5432 refused")


async def test_agent_answers_when_a_tool_fails():
    model = ToolCallingFake(
        messages=iter(
            [
                AIMessage(
                    "", tool_calls=[{"name": "broken_search", "args": {"query": "x"}, "id": "1"}]
                ),
                AIMessage("Search is unavailable right now."),
            ]
        )
    )
    graph = build_agent_graph(model, [broken_search])

    result = await graph.ainvoke({"messages": [HumanMessage("find x")]})

    tool_msg = next(m for m in result["messages"] if isinstance(m, ToolMessage))
    assert tool_msg.status == "error"
    assert "db.internal" not in tool_msg.content
    assert result["messages"][-1].text == "Search is unavailable right now."
