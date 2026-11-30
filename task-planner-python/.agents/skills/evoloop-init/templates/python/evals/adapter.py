"""Framework-agnostic evaluation data structures and AgentAdapter protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class DomainToolCall:
    """A single domain-level tool invocation captured from an agent trajectory."""

    name: str
    args: dict[str, Any]
    turn_index: int
    call_id: str | None = None


@dataclass
class TurnResult:
    """Captured state for a single user turn in a flow."""

    turn_index: int
    user_input: str
    new_messages: list[Any]
    domain_tool_calls: list[DomainToolCall]
    final_response: str
    latency_seconds: float
    openai_turn_messages: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class FlowRunResult:
    """Complete execution trace and metrics for an agentic flow run."""

    case_id: str
    turns: list[TurnResult]
    all_messages: list[Any]
    domain_tool_calls: list[DomainToolCall]
    openai_trajectory: list[dict[str, Any]]
    final_response: str
    total_latency_seconds: float
    fake_client_log: list[dict[str, Any]] = field(default_factory=list)
    skill_loaded: bool = False


@runtime_checkable
class AgentAdapter(Protocol):
    """Framework adapter interface for running single- or multi-turn agent flows."""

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
        """Execute all user turns in `case` and return a standardized FlowRunResult."""
        ...
