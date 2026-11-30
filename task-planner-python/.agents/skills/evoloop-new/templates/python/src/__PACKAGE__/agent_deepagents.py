"""Checkpointer-backed deepagents factory for the __DOMAIN_TITLE__ agent."""

from __future__ import annotations

import os
from typing import Any

from deepagents import create_deep_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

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


def create___DOMAIN___tools(client: __DOMAIN_PASCAL__Client) -> list[Any]:
    """Bind domain tools to an injected __DOMAIN_PASCAL__Client implementation."""
__PYTHON_DEEPAGENTS_TOOLS__


def create___DOMAIN___agent(
    client: __DOMAIN_PASCAL__Client,
    *,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Create the __DOMAIN_TITLE__ agent with a default checkpointer for multi-turn state."""
    resolved_base_url = base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_LLM_BASE_URL
    resolved_model = model or os.environ.get("LLM_MODEL") or DEFAULT_LLM_MODEL
    resolved_api_key = api_key or os.environ.get("LLM_API_KEY") or "not-needed"
    resolved_checkpointer = checkpointer if checkpointer is not None else MemorySaver()

    llm = ChatOpenAI(
        base_url=resolved_base_url,
        model=resolved_model,
        api_key=lambda: resolved_api_key,
        temperature=0,
        use_responses_api=False,
    )
    return create_deep_agent(
        model=llm,
        memory=["./AGENTS.md"],
        skills=["./skills/"],
        tools=create___DOMAIN___tools(client),
        checkpointer=resolved_checkpointer,
        system_prompt=SYSTEM_PROMPT,
    )
