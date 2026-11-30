"""Built-in AgentAdapter for deepagents / LangChain message-based agents."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from .adapter import DomainToolCall, FlowRunResult, TurnResult


def extract_text_content(content: Any) -> str:
    """Extract plain text from a LangChain message content field."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        return "\n".join(p for p in parts if p).strip()
    return str(content).strip()


def detect_skill_loaded(
    messages: list[Any],
    skill_fragment: str = "SKILL.md",
) -> bool:
    """Return True if any middleware tool call in messages read the target skill file."""
    target = skill_fragment.lower()
    for msg in messages:
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                args = tc.get("args") or {}
                if any(target in str(v).lower() for v in args.values()):
                    return True
    return False


def extract_domain_tool_calls(
    messages: list[Any],
    *,
    domain_tools: frozenset[str],
    turn_index: int = 0,
) -> list[DomainToolCall]:
    """Extract only domain tool calls from LangChain messages, ignoring middleware tools."""
    calls: list[DomainToolCall] = []
    for msg in messages:
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                name = tc.get("name", "")
                if name in domain_tools:
                    calls.append(
                        DomainToolCall(
                            name=name,
                            args=dict(tc.get("args") or {}),
                            turn_index=turn_index,
                            call_id=tc.get("id"),
                        )
                    )
    return calls


def to_openai_domain_trajectory(
    messages: list[Any],
    *,
    domain_tools: frozenset[str],
) -> list[dict[str, Any]]:
    """Convert LangChain messages into OpenAI-style trajectory dicts for agentevals.

    Internal middleware tool calls (e.g., reading SKILL.md or AGENTS.md) and their
    corresponding ToolMessages are filtered out so trajectory matching focuses on
    domain agent behavior.
    """
    trajectory: list[dict[str, Any]] = []
    domain_call_ids: set[str] = set()

    for msg in messages:
        if isinstance(msg, HumanMessage):
            trajectory.append(
                {"role": "user", "content": extract_text_content(msg.content)}
            )
        elif isinstance(msg, AIMessage):
            raw_calls = getattr(msg, "tool_calls", None) or []
            filtered_calls = []
            for tc in raw_calls:
                name = tc.get("name", "")
                if name in domain_tools:
                    call_id = tc.get("id")
                    if call_id:
                        domain_call_ids.add(call_id)
                    filtered_calls.append(
                        {
                            "function": {
                                "name": name,
                                "arguments": json.dumps(tc.get("args") or {}, sort_keys=True),
                            }
                        }
                    )

            text = extract_text_content(msg.content)
            if filtered_calls:
                trajectory.append(
                    {
                        "role": "assistant",
                        "content": text,
                        "tool_calls": filtered_calls,
                    }
                )
            elif text:
                trajectory.append({"role": "assistant", "content": text})
        elif isinstance(msg, ToolMessage):
            name = getattr(msg, "name", "")
            call_id = getattr(msg, "tool_call_id", None)
            if name in domain_tools or (call_id and call_id in domain_call_ids):
                trajectory.append(
                    {
                        "role": "tool",
                        "content": extract_text_content(msg.content),
                    }
                )

    return trajectory


class DeepAgentsAdapter:
    """Adapter for deepagents / LangGraph compiled agents supporting `ainvoke`."""

    def __init__(
        self,
        agent_factory: Callable[..., Any],
        *,
        skill_fragment: str = "SKILL.md",
    ) -> None:
        self._agent_factory = agent_factory
        self._skill_fragment = skill_fragment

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
        resolved_thread_id = thread_id or f"eval-{case['id']}-{uuid.uuid4().hex[:8]}"
        config = {"configurable": {"thread_id": resolved_thread_id}}

        turns: list[TurnResult] = []
        all_messages: list[Any] = []
        all_domain_calls: list[DomainToolCall] = []
        total_latency = 0.0

        for idx, user_prompt in enumerate(case["turns"]):
            prev_count = len(all_messages)
            start = time.perf_counter()
            result = await agent.ainvoke(
                {"messages": [("user", user_prompt)]},
                config=config,
            )
            latency = time.perf_counter() - start
            total_latency += latency

            messages = list(result.get("messages", []))
            new_messages = messages[prev_count:]
            all_messages = messages

            turn_calls = extract_domain_tool_calls(
                new_messages, domain_tools=domain_tools, turn_index=idx
            )
            all_domain_calls.extend(turn_calls)

            turn_final = ""
            for msg in reversed(new_messages):
                if isinstance(msg, AIMessage):
                    text = extract_text_content(msg.content)
                    if text:
                        turn_final = text
                        break

            turns.append(
                TurnResult(
                    turn_index=idx,
                    user_input=user_prompt,
                    new_messages=new_messages,
                    domain_tool_calls=turn_calls,
                    final_response=turn_final,
                    latency_seconds=latency,
                    openai_turn_messages=to_openai_domain_trajectory(
                        new_messages, domain_tools=domain_tools
                    ),
                )
            )

        final_response = turns[-1].final_response if turns else ""
        openai_traj = to_openai_domain_trajectory(all_messages, domain_tools=domain_tools)
        call_log = list(getattr(fake_client, "call_log", []))

        return FlowRunResult(
            case_id=case["id"],
            turns=turns,
            all_messages=all_messages,
            domain_tool_calls=all_domain_calls,
            openai_trajectory=openai_traj,
            final_response=final_response,
            total_latency_seconds=total_latency,
            fake_client_log=call_log,
            skill_loaded=detect_skill_loaded(all_messages, self._skill_fragment),
        )
