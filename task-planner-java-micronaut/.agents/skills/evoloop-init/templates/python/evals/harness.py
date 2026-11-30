"""Execution harness for single-turn and multi-turn __DOMAIN_TITLE__ flow evaluations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .adapter import AgentAdapter, DomainToolCall, FlowRunResult, TurnResult
from .deepagents_adapter import (
    DeepAgentsAdapter,
    detect_skill_loaded,
    extract_domain_tool_calls,
    extract_text_content,
    to_openai_domain_trajectory,
)
from .fakes import FakeDomainClient

# TODO(domain): List all domain tool names exposed by your agent.
DOMAIN_TOOLS: frozenset[str] = frozenset({"example_tool"})
DEFAULT_DATASET_PATH = Path(__file__).parent / "datasets" / "__DOMAIN___flows.yaml"


def load_flow_cases(path: Path | str = DEFAULT_DATASET_PATH) -> list[dict[str, Any]]:
    """Load evaluation flow cases from a YAML dataset file."""
    dataset_path = Path(path)
    with dataset_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return list((data or {}).get("cases", []))


def build_fake_client(case: dict[str, Any]) -> FakeDomainClient:
    """Instantiate a deterministic fake client configured for a specific flow case."""
    cfg = case.get("fake_client") or {}
    return FakeDomainClient(fail_mode=cfg.get("fail_mode"))


def create_agent_for_eval(
    *,
    client: Any,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
) -> Any:
    """TODO(domain): Wire this factory to your project's agent constructor.

    Ensure your agent configures a checkpointer (e.g., MemorySaver()) for multi-turn state.
    """
    raise NotImplementedError(
        "Wire evals/harness.py:create_agent_for_eval() to your project's agent factory."
    )


def build_adapter() -> AgentAdapter:
    """Return the configured AgentAdapter (defaults to DeepAgentsAdapter)."""
    return DeepAgentsAdapter(create_agent_for_eval)


async def run_flow_case(
    case: dict[str, Any],
    *,
    adapter: AgentAdapter | None = None,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    thread_id: str | None = None,
) -> FlowRunResult:
    """Run a single-turn or multi-turn evaluation case via the configured AgentAdapter."""
    resolved_adapter = adapter or build_adapter()
    fake_client = build_fake_client(case)
    return await resolved_adapter.run_case(
        case,
        fake_client=fake_client,
        domain_tools=DOMAIN_TOOLS,
        base_url=base_url,
        model=model,
        api_key=api_key,
        thread_id=thread_id,
    )


__all__ = [
    "DEFAULT_DATASET_PATH",
    "DOMAIN_TOOLS",
    "AgentAdapter",
    "DeepAgentsAdapter",
    "DomainToolCall",
    "FlowRunResult",
    "TurnResult",
    "build_adapter",
    "build_fake_client",
    "create_agent_for_eval",
    "detect_skill_loaded",
    "extract_domain_tool_calls",
    "extract_text_content",
    "load_flow_cases",
    "run_flow_case",
    "to_openai_domain_trajectory",
]
