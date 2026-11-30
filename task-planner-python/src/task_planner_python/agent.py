"""Checkpointer-backed deepagents factory for the Task Planner agent."""

from __future__ import annotations

from datetime import datetime
import os
from typing import Any

from deepagents import create_deep_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

from .client import (
    Task,
    TaskPlannerClient,
    format_utc_iso,
    resolve_relative_due_date as resolve_relative_due_date_value,
    to_utc_datetime,
)

DEFAULT_LLM_BASE_URL = "http://localhost:8080/v1"
DEFAULT_LLM_MODEL = "local-model"

# Keep SYSTEM_PROMPT within 120 words and consolidate rules instead of appending patches.
SYSTEM_PROMPT = (
    "You are a Task Planner assistant. Follow AGENTS.md strictly. "
    "Ground every task and date in tool outputs. Never invent tasks or dates. "
    "Call list_tasks to view tasks. "
    "If description, priority, or due date is missing or vague, ask one clarifying question with zero tool calls. "
    "For a relative due date, call resolve_relative_due_date first. "
    "Pass that exact ISO-8601 timestamp to create_task. "
    "For an explicit ISO-8601 due date, call create_task directly. "
    "State the exact ISO-8601 due date from tool outputs in every task reply. "
    "If a tool returns an error, reply briefly and honestly. "
    "Decline out-of-scope requests politely."
)


def _format_task(task: Task) -> str:
    """Format a task as a concise single-line summary."""
    return (
        f"{task.task_id}: {task.description} "
        f"[priority={task.priority}, due_date={format_utc_iso(task.due_date)}]"
    )


def create_task_planner_tools(client: TaskPlannerClient) -> list[Any]:
    """Bind domain tools to an injected TaskPlannerClient implementation."""

    @tool
    def list_tasks() -> str:
        """Return all tasks from the task planner."""
        try:
            tasks = client.list_tasks()
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        if not tasks:
            return "No tasks found."
        return "\n".join(_format_task(task) for task in tasks)

    @tool
    def get_current_time() -> str:
        """Return the current UTC timestamp and weekday.

        Call this tool only when you need the current time.
        Do not call it for explicit ISO-8601 dates or incomplete task requests.
        """
        try:
            current_time = to_utc_datetime(client.get_current_time())
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        return f"{format_utc_iso(current_time)} ({current_time.strftime('%A')})"

    @tool
    def resolve_relative_due_date(relative_due_date: str) -> str:
        """Convert a relative due date phrase into an ISO-8601 UTC timestamp.

        Call this tool only when the user gives a relative due date.
        Never call it for explicit ISO-8601 dates or incomplete task requests.

        Args:
            relative_due_date: Relative due date phrase such as tomorrow at 10:00 UTC.
        """
        try:
            reference_time = client.get_current_time()
            resolved = resolve_relative_due_date_value(relative_due_date, reference_time)
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        return format_utc_iso(resolved)

    @tool
    def create_task(description: str, priority: str, due_date: datetime) -> str:
        """Create a task with a description, priority, and ISO-8601 due date.

        Call this tool only when all three fields are complete.
        Pass the exact ISO-8601 UTC timestamp from resolve_relative_due_date for relative dates.

        Args:
            description: Non-empty task description.
            priority: Priority level (low, medium, or high).
            due_date: Task due date and time in ISO-8601 UTC format.
        """
        try:
            task = client.create_task(
                description=description,
                priority=priority,
                due_date=due_date,
            )
        except (ValueError, RuntimeError) as exc:
            return f"Error: {exc}"
        return f"Created {_format_task(task)}"

    return [list_tasks, create_task, get_current_time, resolve_relative_due_date]


def create_task_planner_agent(
    client: TaskPlannerClient,
    *,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Create the Task Planner agent with a default checkpointer for multi-turn state."""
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
        tools=create_task_planner_tools(client),
        checkpointer=resolved_checkpointer,
        system_prompt=SYSTEM_PROMPT,
    )
