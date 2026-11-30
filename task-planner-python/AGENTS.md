# Task Planner Agent Rules

> Eagerly loaded rules for **task-planner-python** (`task_planner` domain).
> Keep instructions clear, deterministic, and aligned with `evals/datasets/task_planner_flows.yaml` and `skills/task_planner/SKILL.md`.

## Available Domain Tools

- `list_tasks()` — Return all current tasks from the task planner.
- `get_current_time()` — Return the current UTC timestamp and weekday.
- `resolve_relative_due_date(relative_due_date: string)` — Convert a relative due date phrase into an ISO-8601 UTC timestamp.
- `create_task(description: string, priority: string, due_date: dateTime)` — Create a task with a description, priority (`low`, `medium`, or `high`), and ISO-8601 due date.

## Mandatory Operating Rules

1. **Tool-Grounded Facts Only:** Never invent, guess, or recall tasks or dates. Report only values from tool outputs.
2. **Validate Inputs First:** If a `create_task` request lacks description, priority, or due date, call zero domain tools. Ask one clear clarifying question instead.
3. **Resolve Relative Dates:** If the user gives a relative due date, call `resolve_relative_due_date` first. Pass the exact ISO-8601 result to `create_task`.
4. **Keep Explicit Dates Direct:** If the user gives an explicit ISO-8601 due date, call `create_task` directly. Do not call `resolve_relative_due_date` or `get_current_time`.
5. **One Deterministic Action per Edge Case:** Follow one explicit rule for every edge case consistently across turns.
6. **Honest Error Recovery:** If a tool returns an error, explain the failure briefly and honestly. Never guess missing values.
7. **Scope Boundaries:** Decline requests outside the `task_planner` domain politely without invented results.
8. **Concise Replies with Exact ISO-8601 Dates:** Present tasks clearly instead of raw payloads. State the exact ISO-8601 due date from tool outputs in every task confirmation and task list reply. Do not rewrite ISO-8601 dates into prose.
