"""External client Protocol and default in-memory implementation for Task Planner."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re
from typing import Protocol, runtime_checkable

VALID_PRIORITIES: frozenset[str] = frozenset({"low", "medium", "high"})

_WEEKDAYS: dict[str, int] = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

_RELATIVE_DURATION_RE = re.compile(
    r"^in\s+(\d+)\s+(hour|hours|minute|minutes)$",
    re.IGNORECASE,
)
_RELATIVE_DATE_RE = re.compile(
    r"^(today|tomorrow|in\s+\d+\s+days?|(?:(?:next|this)\s+)?"
    r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))"
    r"(?:\s+(?:at\s+)?(.+))?$",
    re.IGNORECASE,
)
_TIME_RE = re.compile(
    r"^(\d{1,2})(?::(\d{2}))?(?::(\d{2}))?\s*(am|pm)?(?:\s*(utc|z))?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Task:
    """Immutable task item returned by Task Planner client operations."""

    task_id: str
    description: str
    priority: str
    due_date: datetime


def normalize_priority(priority: str) -> str:
    """Normalize and validate a task priority value."""
    cleaned = priority.strip().lower()
    if cleaned not in VALID_PRIORITIES:
        raise ValueError("Priority must be low, medium, or high.")
    return cleaned


def normalize_description(description: str) -> str:
    """Trim and validate a non-empty task description."""
    cleaned = description.strip()
    if not cleaned:
        raise ValueError("Task description cannot be empty.")
    return cleaned


def parse_due_date(due_date: datetime | str) -> datetime:
    """Parse an ISO-8601 date-time string or validate a datetime instance."""
    if isinstance(due_date, datetime):
        return due_date
    cleaned = due_date.strip()
    if not cleaned:
        raise ValueError("Due date cannot be empty.")
    try:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Due date must use ISO-8601 date-time format.") from exc


def to_utc_datetime(value: datetime) -> datetime:
    """Convert a datetime to a timezone-aware UTC datetime."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def format_utc_iso(value: datetime) -> str:
    """Format a datetime as an ISO-8601 UTC timestamp with a Z suffix."""
    return to_utc_datetime(value).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_utc_time(raw_time: str) -> tuple[int, int, int]:
    """Parse a UTC time string into hour, minute, and second integers."""
    match = _TIME_RE.match(raw_time.strip())
    if not match:
        raise ValueError("Time must use HH:MM UTC or 12-hour AM or PM UTC format.")

    hour = int(match.group(1))
    minute_text = match.group(2)
    second_text = match.group(3)
    meridiem = match.group(4).lower() if match.group(4) else None

    if meridiem is None and minute_text is None:
        raise ValueError("Time without AM or PM must include minutes.")

    minute = int(minute_text) if minute_text is not None else 0
    second = int(second_text) if second_text is not None else 0

    if meridiem is not None:
        if not 1 <= hour <= 12:
            raise ValueError("12-hour clock hours must be between 1 and 12.")
        if meridiem == "am":
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12
    elif not 0 <= hour <= 23:
        raise ValueError("Hour must be between 0 and 23.")

    if not 0 <= minute <= 59 or not 0 <= second <= 59:
        raise ValueError("Minutes and seconds must be between 0 and 59.")

    return hour, minute, second


def resolve_relative_due_date(expression: str, reference_time: datetime) -> datetime:
    """Resolve a relative due date phrase from a reference UTC datetime."""
    cleaned = " ".join(expression.strip().split())
    if not cleaned:
        raise ValueError("Relative due date cannot be empty.")

    ref = to_utc_datetime(reference_time)

    duration_match = _RELATIVE_DURATION_RE.match(cleaned)
    if duration_match:
        amount = int(duration_match.group(1))
        unit = duration_match.group(2).lower()
        delta = timedelta(hours=amount) if unit.startswith("hour") else timedelta(minutes=amount)
        return (ref + delta).replace(microsecond=0)

    date_match = _RELATIVE_DATE_RE.match(cleaned)
    if not date_match:
        raise ValueError(
            "Unsupported relative due date. Use phrases such as tomorrow at 10:00 UTC or next Monday at 09:00 UTC."
        )

    date_phrase = date_match.group(1).lower()
    time_phrase = date_match.group(2)

    if date_phrase == "today":
        days_ahead = 0
    elif date_phrase == "tomorrow":
        days_ahead = 1
    elif date_phrase.startswith("in "):
        days_ahead = int(date_phrase.split()[1])
    else:
        parts = date_phrase.split()
        modifier = parts[0] if len(parts) == 2 else None
        weekday_name = parts[-1]
        target_weekday = _WEEKDAYS[weekday_name]
        offset = (target_weekday - ref.weekday()) % 7
        days_ahead = offset if modifier == "this" else (offset or 7)

    target_date = ref.date() + timedelta(days=days_ahead)
    if time_phrase:
        hour, minute, second = _parse_utc_time(time_phrase)
    else:
        hour, minute, second = ref.hour, ref.minute, ref.second

    return datetime(
        target_date.year,
        target_date.month,
        target_date.day,
        hour,
        minute,
        second,
        tzinfo=timezone.utc,
    )


@runtime_checkable
class TaskPlannerClient(Protocol):
    """Protocol that isolates external task storage for deterministic evaluations."""

    def get_current_time(self) -> datetime: ...

    def list_tasks(self) -> list[Task]: ...

    def create_task(
        self,
        description: str,
        priority: str,
        due_date: datetime,
    ) -> Task: ...


class DefaultTaskPlannerClient:
    """Runnable default client backed by in-memory task storage."""

    def __init__(
        self,
        initial_tasks: list[Task] | None = None,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._tasks: list[Task] = list(initial_tasks or [])
        self._clock: Callable[[], datetime] = clock or (lambda: datetime.now(timezone.utc))

    def get_current_time(self) -> datetime:
        """Return the current UTC datetime from the configured clock."""
        return to_utc_datetime(self._clock())

    def list_tasks(self) -> list[Task]:
        """Return all stored tasks."""
        # TODO(domain): Replace in-memory storage with a production backend call.
        return list(self._tasks)

    def create_task(
        self,
        description: str,
        priority: str,
        due_date: datetime,
    ) -> Task:
        """Create and store a new task."""
        cleaned_description = normalize_description(description)
        cleaned_priority = normalize_priority(priority)
        parsed_due_date = parse_due_date(due_date)
        # TODO(domain): Replace in-memory storage with a production backend call.
        task = Task(
            task_id=f"task-{len(self._tasks) + 1}",
            description=cleaned_description,
            priority=cleaned_priority,
            due_date=parsed_due_date,
        )
        self._tasks.append(task)
        return task
