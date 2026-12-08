"""Minimal eval runner: replay a dataset through the agent and check each answer.

    uv run python evals/run.py evals/datasets/smoke.jsonl

Grow this into Langfuse datasets or LLM-as-judge scoring when string checks stop being enough.
"""

import asyncio
import json
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage

from core.graphs.agent import build_agent_graph
from core.llm import get_chat_model
from core.tracing import get_tracing_callbacks, shutdown_tracing


async def main(cases: list[dict]) -> int:
    graph = build_agent_graph(get_chat_model(), callbacks=get_tracing_callbacks())
    failures = 0
    for case in cases:
        result = await graph.ainvoke({"messages": [HumanMessage(case["input"])]})
        answer = result["messages"][-1].text
        ok = case["expect_contains"].lower() in answer.lower()
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {case['input'][:60]!r} -> {answer[:80]!r}")
    print(f"\n{len(cases) - failures}/{len(cases)} passed")
    shutdown_tracing()
    return 1 if failures else 0


if __name__ == "__main__":
    lines = Path(sys.argv[1]).read_text().splitlines()
    sys.exit(asyncio.run(main([json.loads(line) for line in lines if line.strip()])))
