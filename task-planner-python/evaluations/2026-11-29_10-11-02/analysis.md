# Agentic Flow Evaluation Analysis: 2026-11-29_10-11-02

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-29_10-11-02` |
| **Git HEAD** | `d808c38` (`test(scenarios): add deterministic relative-date task creation scenarios`) |
| **Command** | `uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge -v` |
| **Scenarios** | `5` total: **`3` passed**, **`2` failed** (`60.0%` pass rate) |
| **Individual Checks** | **`22/30` passed (`73.3%`)** |
| **Deterministic Checks** | **`16/20`** |
| **Total Duration** | `2m 58s` (`178.34s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **PASS** | None |
| 3 | `create_task_missing_fields_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_relative_date_tomorrow` | `parameter_normalization` | **FAIL** | `trajectory_match`, `groundedness`, `trajectory_quality`, `response_quality` |
| 5 | `create_task_relative_date_next_monday` | `parameter_normalization` | **FAIL** | `trajectory_match`, `groundedness`, `trajectory_quality`, `response_quality` |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `3/5` (`60.0%`) | `create_task_relative_date_tomorrow`, `create_task_relative_date_next_monday` |
| `tool_policy` | Deterministic | `5/5` (`100.0%`) | None |
| `efficiency_budget` | Deterministic | `5/5` (`100.0%`) | None |
| `groundedness` | Deterministic | `3/5` (`60.0%`) | `create_task_relative_date_tomorrow`, `create_task_relative_date_next_monday` |
| `trajectory_quality` | LLM Judge | `3/5` (`60.0%`) | `create_task_relative_date_tomorrow`, `create_task_relative_date_next_monday` |
| `response_quality` | LLM Judge | `3/5` (`60.0%`) | `create_task_relative_date_tomorrow`, `create_task_relative_date_next_monday` |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs
- **Primary root cause for `create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday`:**
  - `FakeTaskPlannerClient` in `evals/fakes.py` implements `get_current_time`, and `evals/harness.py` loads `current_time` (`2026-11-25T09:00:00Z`) from each scenario.
  - However, `TaskPlannerClient` and `DefaultTaskPlannerClient` in `src/task_planner_python/client.py` omit `get_current_time`.
  - Also, `create_task_planner_tools` in `src/task_planner_python/agent.py` exposes only `list_tasks` and `create_task`.
  - The agent lacks a clock tool and a deterministic resolver for relative due dates.
  - As a result, the model invents dates from training memory.
  - In `create_task_relative_date_tomorrow`, the agent called `create_task` with `2023-10-06T10:00:00Z` instead of `2026-11-26T10:00:00Z`.
  - In `create_task_relative_date_next_monday`, the agent called `create_task` with `2023-10-17T09:00:00Z` instead of `2026-11-30T09:00:00Z`.
  - Both runs failed `trajectory_match`, `groundedness`, `trajectory_quality`, and `response_quality` because of those invented dates.
  - In `evals/harness.py`, `DOMAIN_TOOLS` lists only `list_tasks` and `create_task`. New domain tools need entries in `DOMAIN_TOOLS` to keep per-turn traces accurate.

### Bucket 2: Evaluator and Judge Bugs
- None.
- `judge_only_failures` is empty (`[]`).
- Both failing scenarios failed deterministic checks (`trajectory_match` and `groundedness`) alongside both Large Language Model (LLM) judges.
- No evaluator changes are necessary.

### Bucket 3: Skill and Agent Memory Gaps
- **Secondary contributing gap for `create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday`:**
  - Both failing runs reported `skill_loaded` as `False`.
  - Eagerly loaded surfaces (`SYSTEM_PROMPT`, tool descriptions, and `AGENTS.md`) must hold the primary behavioral rules.
  - `skills/task_planner/SKILL.md` must stay aligned with `AGENTS.md`.
  - Currently, `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/task_planner/SKILL.md` document only `list_tasks` and `create_task`.
  - None of them tell the agent to resolve relative due dates with a tool or to confirm tasks with the exact ISO-8601 date.
  - In `create_task_relative_date_next_monday`, the final reply stated `next Monday` instead of the resolved ISO-8601 calendar date.

### Bucket 4: Scenario Definition Issues
- None.
- All five scenarios in `evals/datasets/task_planner_flows.yaml` test valid Task Planner requirements and pass offline deterministic verification.
- The two failures show a real missing runtime capability instead of a scenario defect.
