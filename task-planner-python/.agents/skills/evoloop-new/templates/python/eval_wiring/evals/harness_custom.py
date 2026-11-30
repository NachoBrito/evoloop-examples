"""Execution harness for single-turn and multi-turn __DOMAIN_TITLE__ flow evaluations."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

import yaml

from __PACKAGE__.agent import create___DOMAIN___agent
from .adapter import AgentAdapter, DomainToolCall, FlowRunResult, TurnResult
from .fakes import Fake__DOMAIN_PASCAL__Client

DOMAIN_TOOLS: frozenset[str] = __PYTHON_DOMAIN_TOOLS_SET__
DEFAULT_DATASET_PATH = Path(__file__).parent / "datasets" / "__DOMAIN___flows.yaml"


def load_flow_cases(path: Path | str = DEFAULT_DATASET_PATH) -> list[dict[str, Any]]:
    """Load evaluation flow cases from a YAML dataset file."""
    dataset_path = Path(path)
    with dataset_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return list((data or {}).get("cases", []))


def build_fake_client(case: dict[str, Any]) -> Fake__DOMAIN_PASCAL__Client:
    """Instantiate a deterministic fake client configured for a specific flow case."""
    cfg = case.get("fake_client") or {}
    return Fake__DOMAIN_PASCAL__Client(fail_mode=cfg.get("fail_mode"))


def create_agent_for_eval(
    *,
    client: Any,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
) -> Any:
    """Create the __DOMAIN_TITLE__ agent wired to the injected deterministic fake client."""
    return create___DOMAIN___agent(
        client=client,
        base_url=base_url,
        model=model,
        api_key=api_key,
    )


class CustomAgentAdapter:
    """Framework-agnostic AgentAdapter bridging __DOMAIN_PASCAL__Agent.arun_turn() to FlowRunResult."""

    def __init__(self, agent_factory=create_agent_for_eval):
        self._agent_factory = agent_factory

    async def run_case(
        self,
        case: dict[str, Any],
        *,
        fake_client: Any,
        domain_tools: frozenset[str],
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        thread_id: str | None = None,
    ) -> FlowRunResult:
        agent = self._agent_factory(
            client=fake_client,
            base_url=base_url,
            model=model,
            api_key=api_key,
        )
        tid = thread_id or f"eval-{case.get('id', 'case')}-{uuid.uuid4().hex[:8]}"
        turns: list[TurnResult] = []
        all_domain_calls: list[DomainToolCall] = []
        openai_trajectory: list[dict[str, Any]] = []
        total_latency = 0.0
        skill_loaded = False

        for turn_index, user_input in enumerate(case.get("turns") or []):
            t0 = time.perf_counter()
            raw = await agent.arun_turn(user_input, thread_id=tid)
            elapsed = time.perf_counter() - t0
            total_latency += elapsed

            reply = str(raw.get("final_response", ""))
            skill_loaded = skill_loaded or bool(raw.get("skill_loaded", False))
            turn_calls = [
                DomainToolCall(
                    name=str(tc["name"]),
                    args=dict(tc.get("args") or {}),
                    turn_index=turn_index,
                )
                for tc in (raw.get("tool_calls") or [])
                if str(tc.get("name")) in domain_tools
            ]
            turn_msgs: list[dict[str, Any]] = [{"role": "user", "content": user_input}]
            if turn_calls:
                turn_msgs.append(
                    {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "function": {
                                    "name": tc.name,
                                    "arguments": json.dumps(tc.args, sort_keys=True),
                                }
                            }
                            for tc in turn_calls
                        ],
                    }
                )
            if reply:
                turn_msgs.append({"role": "assistant", "content": reply})

            all_domain_calls.extend(turn_calls)
            openai_trajectory.extend(turn_msgs)
            turns.append(
                TurnResult(
                    turn_index=turn_index,
                    user_input=user_input,
                    new_messages=list(raw.get("messages") or []),
                    domain_tool_calls=turn_calls,
                    final_response=reply,
                    latency_seconds=elapsed,
                    openai_turn_messages=turn_msgs,
                )
            )

        return FlowRunResult(
            case_id=str(case.get("id", "unknown")),
            turns=turns,
            all_messages=agent.checkpointer.get_messages(tid),
            domain_tool_calls=all_domain_calls,
            openai_trajectory=openai_trajectory,
            final_response=turns[-1].final_response if turns else "",
            total_latency_seconds=total_latency,
            fake_client_log=list(getattr(fake_client, "call_log", [])),
            skill_loaded=skill_loaded,
        )


def build_adapter() -> AgentAdapter:
    """Return the configured AgentAdapter."""
    return CustomAgentAdapter(create_agent_for_eval)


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
    "CustomAgentAdapter",
    "DomainToolCall",
    "FlowRunResult",
    "TurnResult",
    "build_adapter",
    "build_fake_client",
    "create_agent_for_eval",
    "load_flow_cases",
    "run_flow_case",
]
