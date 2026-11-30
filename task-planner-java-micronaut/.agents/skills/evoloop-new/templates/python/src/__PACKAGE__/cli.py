"""Runnable CLI entrypoint for __PROJECT_NAME__."""

from __future__ import annotations

import argparse
import sys
from typing import Any

from .agent import create___DOMAIN___agent
from .client import Default__DOMAIN_PASCAL__Client


def _extract_reply(result: Any) -> str:
    if isinstance(result, dict):
        if "final_response" in result:
            return str(result["final_response"])
        messages = result.get("messages") or []
        for msg in reversed(messages):
            role = getattr(msg, "type", None) or (msg.get("role") if isinstance(msg, dict) else None)
            if role in {"ai", "assistant"}:
                content = getattr(msg, "content", None) if not isinstance(msg, dict) else msg.get("content")
                if isinstance(content, str) and content.strip():
                    return content.strip()
    return str(result)


def _send_turn(agent: Any, prompt: str, thread_id: str) -> str:
    if hasattr(agent, "run_turn"):
        return _extract_reply(agent.run_turn(prompt, thread_id=thread_id))
    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return _extract_reply(result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the __DOMAIN_TITLE__ agent interactively or with --prompt.")
    parser.add_argument("--prompt", default=None, help="Run a single user prompt and exit.")
    parser.add_argument("--thread-id", default="interactive", help="Conversation thread ID for checkpointer state.")
    parser.add_argument("--base-url", default=None, help="Override LLM_BASE_URL.")
    parser.add_argument("--model", default=None, help="Override LLM_MODEL.")
    parser.add_argument("--api-key", default=None, help="Override LLM_API_KEY.")
    args = parser.parse_args(argv)

    agent = create___DOMAIN___agent(
        client=Default__DOMAIN_PASCAL__Client(),
        base_url=args.base_url,
        model=args.model,
        api_key=args.api_key,
    )

    if args.prompt:
        print(_send_turn(agent, args.prompt, args.thread_id))
        return 0

    print("__DOMAIN_TITLE__ agent ready. Type 'exit' or Ctrl-D to quit.")
    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input or user_input.lower() in {"exit", "quit"}:
            break
        print(f"agent> {_send_turn(agent, user_input, args.thread_id)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
