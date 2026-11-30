"""Deterministic fake client with fault injection for Task Planner evaluations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from task_planner_python.client import (
    Task,
    normalize_description,
    normalize_priority,
    parse_due_date,
)


def default_fixture_tasks() -> list[Task]:
    """Return deterministic fixture tasks for evaluation runs."""
    return [
        Task(
            task_id="task-1",
            description="Prepare quarterly budget",
            priority="high",
            due_date=datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc),
        ),
        Task(
            task_id="task-2",
            description="Book team offsite",
            priority="medium",
            due_date=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
        ),
    ]


def default_reference_time() -> datetime:
    """Return a deterministic reference UTC timestamp for evaluation runs."""
    return datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc)


@dataclass
class FakeTaskPlannerClient:
    """Deterministic test double that implements TaskPlannerClient with fault injection."""

    fail_mode: str | None = None
    tasks: list[Task] = field(default_factory=default_fixture_tasks)
    current_time: datetime = field(default_factory=default_reference_time)
    call_log: list[dict[str, Any]] = field(default_factory=list)

    def _check_faults(self) -> None:
        if self.fail_mode == "service_outage":
            raise RuntimeError("Simulated service outage.")

    def get_current_time(self) -> datetime:
        """Return the configured deterministic reference UTC timestamp."""
        self.call_log.append({"method": "get_current_time"})
        self._check_faults()
        return self.current_time

    def list_tasks(self) -> list[Task]:
        """Return deterministic fixture tasks."""
        self.call_log.append({"method": "list_tasks"})
        self._check_faults()
        return list(self.tasks)

    def create_task(
        self,
        description: str,
        priority: str,
        due_date: datetime,
    ) -> Task:
        """Validate inputs and append a deterministic task to the fixture store."""
        parsed_due_date = parse_due_date(due_date)
        self.call_log.append(
            {
                "method": "create_task",
                "description": description,
                "priority": priority,
                "due_date": parsed_due_date.isoformat(),
            }
        )
        self._check_faults()
        cleaned_description = normalize_description(description)
        cleaned_priority = normalize_priority(priority)
        task = Task(
            task_id=f"task-{len(self.tasks) + 1}",
            description=cleaned_description,
            priority=cleaned_priority,
            due_date=parsed_due_date,
        )
        self.tasks.append(task)
        return task
