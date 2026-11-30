# Proposed Improvement Tasks: 2026-11-29_10-11-02

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** Reach `5/5` passing scenarios (`30/30` checks) by adding deterministic relative-date resolution grounded in the injected client clock.

---

## 1. Code Fixes

- [x] **Add `get_current_time` and deterministic relative-date parsing to the client module** (`src/task_planner_python/client.py`):
  - Add `get_current_time(self) -> datetime` to `TaskPlannerClient`.
  - Implement `get_current_time` on `DefaultTaskPlannerClient` with an optional injectable clock function that defaults to UTC now.
  - Add a deterministic helper `resolve_relative_due_date(expression: str, reference_time: datetime) -> datetime` for relative dates such as `tomorrow at 10:00 UTC` and `next Monday at 09:00 UTC`.
  - *Behavioral target:* Satisfies `create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday` (`trajectory_match`, `groundedness`, `trajectory_quality`, `response_quality`).
  - *Constitutional check:* Upholds Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution), Principle 4 (Deterministic First, Probabilistic Where Necessary), and Principle 6 (Tools as Typed, Injectable Contracts). Violates zero principles.
  - *Verification:* Add offline unit tests in `tests/test_eval_framework.py` for `DefaultTaskPlannerClient.get_current_time` and `resolve_relative_due_date`.

- [x] **Expose relative-date resolution and clock tools and refine `SYSTEM_PROMPT`** (`src/task_planner_python/agent.py`):
  - Add `resolve_relative_due_date(relative_due_date: str) -> str` and `get_current_time() -> str` in `create_task_planner_tools(client)` using `client.get_current_time()`.
  - Return exact ISO-8601 UTC timestamps (`YYYY-MM-DDTHH:MM:SSZ`) from `resolve_relative_due_date` and include the weekday with the ISO-8601 UTC timestamp in `get_current_time`.
  - Write explicit tool docstrings stating when to call `resolve_relative_due_date` (only for relative due dates, never for explicit ISO-8601 dates or missing fields).
  - Consolidate `SYSTEM_PROMPT` within `120` words to resolve relative due dates with `resolve_relative_due_date` and to state the exact ISO-8601 due date in confirmations.
  - *Behavioral target:* Satisfies `create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday` without regressing `create_task_happy_path` or `create_task_missing_fields_no_tools`.
  - *Constitutional check:* Upholds Principle 4 (Deterministic First, Probabilistic Where Necessary), Principle 5 (Context, Prompt, and Attention Budget), Principle 6 (Tools as Typed, Injectable Contracts), and Principle 7 (Transparent, Deletable Agent Flows). Respects `max_system_prompt_words` (`<= 120` words). Violates zero principles.
  - *Verification:* Run offline tool schema, tool invocation, and `test_system_prompt_respects_word_budget` tests in `tests/test_eval_framework.py`.

- [x] **Register new domain tools in the harness and add offline regression tests** (`evals/harness.py`, `tests/test_eval_framework.py`):
  - Add `get_current_time` and `resolve_relative_due_date` to `DOMAIN_TOOLS` in `evals/harness.py` so per-turn traces capture every domain tool call.
  - Update existing tool-set assertions and add offline regression tests in `tests/test_eval_framework.py` for clock injection, relative-date resolution, and invalid expressions.
  - *Behavioral target:* Keeps per-turn traces and `max_tool_calls` enforcement accurate across all five scenarios.
  - *Constitutional check:* Upholds Principle 8 (Per-Turn Observability and Replayable Traces) and Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands). Violates zero principles.
  - *Verification:* Run `uv run pytest` and confirm 100% pass in under 30 seconds.

---

## 2. Skill and Agent Memory Updates

- [x] **Update domain tool list and relative-date rules in `AGENTS.md` and `SKILL.md`** (`AGENTS.md`, `skills/task_planner/SKILL.md`):
  - Document `resolve_relative_due_date(relative_due_date: string)` and `get_current_time()` in both `AGENTS.md` and `skills/task_planner/SKILL.md`.
  - Add one deterministic rule: when the user gives a relative due date, call `resolve_relative_due_date`, pass the exact ISO-8601 result to `create_task`, and state that ISO-8601 date in the reply.
  - Add a guardrail: when the user gives an explicit ISO-8601 date, call `create_task` directly. When required fields are missing, call zero tools.
  - *Behavioral target:* Satisfies `create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday` (`trajectory_match`, `groundedness`, `trajectory_quality`, `response_quality`) while keeping `create_task_happy_path` and `create_task_missing_fields_no_tools` passing.
  - *Constitutional check:* Upholds Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution) and Principle 5 (Context, Prompt, and Attention Budget). Places primary rules in eagerly loaded `AGENTS.md` because `skill_loaded` reported `False`. Violates zero principles.
  - *Verification:* Review `AGENTS.md` and `skills/task_planner/SKILL.md` for alignment and compliance with `writing-guide.md`.

---

## 3. Scenario Updates

- [x] **No scenario changes required:** Raw report evidence confirms all five scenarios in `evals/datasets/task_planner_flows.yaml` test valid Task Planner behavior. Both failures come from missing runtime clock and relative-date resolution tools rather than scenario defects. Upholds Principle 1 (Evals Before Features and Anti-Reward-Hacking).
