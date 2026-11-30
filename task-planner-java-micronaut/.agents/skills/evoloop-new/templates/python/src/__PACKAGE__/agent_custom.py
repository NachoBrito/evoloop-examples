"""Framework-agnostic, checkpointer-backed OpenAI-compatible agent for __DOMAIN_TITLE__."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .client import __DOMAIN_PASCAL__Client

DEFAULT_LLM_BASE_URL = "http://localhost:8080/v1"
DEFAULT_LLM_MODEL = "local-model"

# Keep SYSTEM_PROMPT compact (<= 120 words) and refactor rather than append patches.
SYSTEM_PROMPT = (
    "You are a helpful __DOMAIN_TITLE__ assistant. Follow AGENTS.md strictly. "
    "Ground every factual statement in domain tool outputs and never fabricate data. "
    "If a request is vague or missing required identifiers, ask one clear clarifying question without calling tools. "
    "If a tool returns an error, reply briefly and honestly without guessing missing values. "
    "Politely decline requests outside the __DOMAIN__ domain."
)


@dataclass
class ConversationStateStore:
    """In-memory thread-scoped checkpointer for deterministic multi-turn state persistence."""

    threads: dict[str, list[dict[str, Any]]] = field(default_factory=dict)

    def get_messages(self, thread_id: str) -> list[dict[str, Any]]:
        return list(self.threads.get(thread_id, []))

    def append_messages(self, thread_id: str, messages: list[dict[str, Any]]) -> None:
        self.threads.setdefault(thread_id, []).extend(messages)


def create___DOMAIN___tools(client: __DOMAIN_PASCAL__Client) -> dict[str, Callable[[str], str]]:
    """Bind domain tool functions to an injected __DOMAIN_PASCAL__Client implementation."""
__PYTHON_CUSTOM_TOOLS__


ChatTransport = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass
class __DOMAIN_PASCAL__Agent:
    """Minimal runnable OpenAI-compatible tool-calling agent with checkpointer persistence."""

    client: __DOMAIN_PASCAL__Client
    tools: dict[str, Callable[[str], str]]
    system_prompt: str = SYSTEM_PROMPT
    base_url: str = DEFAULT_LLM_BASE_URL
    model: str = DEFAULT_LLM_MODEL
    api_key: str = "not-needed"
    checkpointer: ConversationStateStore = field(default_factory=ConversationStateStore)
    transport: ChatTransport | None = None
    max_tool_rounds: int = 4

    def _tool_schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": f"Run {name.replace('_', ' ')} for a concrete query identifier.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Concrete identifier or query string.",
                            }
                        },
                        "required": ["query"],
                    },
                },
            }
            for name in self.tools
        ]

    def _post_chat_completions(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.transport is not None:
            return self.transport(payload)
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM endpoint unreachable at {url}: {exc}") from exc

    def invoke_tool(self, tool_name: str, query: str) -> str:
        """Execute a bound domain tool with uniform error handling."""
        if tool_name not in self.tools:
            return f"Error: Unknown tool '{tool_name}'."
        return self.tools[tool_name](query)

    def record_turn(self, thread_id: str, user_input: str, assistant_reply: str) -> list[dict[str, Any]]:
        """Persist a user/assistant turn in the configured checkpointer."""
        turn_messages = [
            {"role": "user", "content": user_input},
            {"role": "assistant", "content": assistant_reply},
        ]
        self.checkpointer.append_messages(thread_id, turn_messages)
        return self.checkpointer.get_messages(thread_id)

    def run_turn(self, user_input: str, *, thread_id: str = "default") -> dict[str, Any]:
        """Execute one conversational turn with OpenAI-compatible tool calling and state persistence."""
        history = self.checkpointer.get_messages(thread_id)
        messages: list[dict[str, Any]] = [{"role": "system", "content": self.system_prompt}, *history]
        new_messages: list[dict[str, Any]] = [{"role": "user", "content": user_input}]
        messages.append(new_messages[0])

        captured_calls: list[dict[str, Any]] = []
        final_response = ""

        for _ in range(self.max_tool_rounds + 1):
            payload = {
                "model": self.model,
                "temperature": 0,
                "messages": messages,
                "tools": self._tool_schemas(),
            }
            data = self._post_chat_completions(payload)
            choice = (data.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            tool_calls = msg.get("tool_calls") or []

            if tool_calls:
                assistant_msg = {
                    "role": "assistant",
                    "content": msg.get("content") or "",
                    "tool_calls": tool_calls,
                }
                messages.append(assistant_msg)
                new_messages.append(assistant_msg)

                for tc in tool_calls:
                    fn = tc.get("function") or {}
                    name = str(fn.get("name") or "")
                    raw_args = fn.get("arguments") or "{}"
                    try:
                        parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    except json.JSONDecodeError:
                        parsed_args = {}
                    query = str(parsed_args.get("query", ""))
                    captured_calls.append({"name": name, "args": parsed_args})
                    tool_output = self.invoke_tool(name, query)
                    tool_msg = {
                        "role": "tool",
                        "tool_call_id": str(tc.get("id") or f"call_{len(captured_calls)}"),
                        "name": name,
                        "content": tool_output,
                    }
                    messages.append(tool_msg)
                    new_messages.append(tool_msg)
                continue

            final_response = str(msg.get("content") or "").strip()
            reply_msg = {"role": "assistant", "content": final_response}
            messages.append(reply_msg)
            new_messages.append(reply_msg)
            break

        self.checkpointer.append_messages(thread_id, new_messages)
        return {
            "final_response": final_response,
            "tool_calls": captured_calls,
            "messages": new_messages,
            "skill_loaded": False,
        }

    async def arun_turn(self, user_input: str, *, thread_id: str = "default") -> dict[str, Any]:
        """Async wrapper around run_turn() for evaluation adapters."""
        return self.run_turn(user_input, thread_id=thread_id)


def create___DOMAIN___agent(
    client: __DOMAIN_PASCAL__Client,
    *,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    checkpointer: ConversationStateStore | None = None,
    transport: ChatTransport | None = None,
) -> __DOMAIN_PASCAL__Agent:
    """Create the __DOMAIN_TITLE__ agent with a default checkpointer for multi-turn state."""
    return __DOMAIN_PASCAL__Agent(
        client=client,
        tools=create___DOMAIN___tools(client),
        system_prompt=SYSTEM_PROMPT,
        base_url=base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_LLM_BASE_URL,
        model=model or os.environ.get("LLM_MODEL") or DEFAULT_LLM_MODEL,
        api_key=api_key or os.environ.get("LLM_API_KEY") or "not-needed",
        checkpointer=checkpointer if checkpointer is not None else ConversationStateStore(),
        transport=transport,
    )
