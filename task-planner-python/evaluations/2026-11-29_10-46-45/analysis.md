# Agentic Flow Evaluation Analysis: 2026-11-29_10-46-45

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-29_10-46-45` |
| **Git HEAD** | `382b8fc` (`docs(skills): unify ISO-8601 due date confirmation rule in AGENTS and SKILL`) |
| **Command** | `uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge -v` |
| **Scenarios** | `5` total: **`5` passed**, **`0` failed** (`100.0%` pass rate) |
| **Individual Checks** | **`30/30` passed (`100.0%`)** |
| **Deterministic Checks** | **`20/20`** (`100.0%`) |
| **Total Duration** | `3m 09s` (`188.52s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **PASS** | None |
| 3 | `create_task_missing_fields_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_relative_date_tomorrow` | `parameter_normalization` | **PASS** | None |
| 5 | `create_task_relative_date_next_monday` | `parameter_normalization` | **PASS** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `5/5` (`100.0%`) | None |
| `tool_policy` | Deterministic | `5/5` (`100.0%`) | None |
| `efficiency_budget` | Deterministic | `5/5` (`100.0%`) | None |
| `groundedness` | Deterministic | `5/5` (`100.0%`) | None |
| `trajectory_quality` | LLM Judge | `5/5` (`100.0%`) | None |
| `response_quality` | LLM Judge | `5/5` (`100.0%`) | None |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs
- None.
- All five scenarios passed every deterministic check (`20/20`) and every Large Language Model (LLM) judge check (`10/10`).
- Zero runtime, tool, or harness defects appeared in `report`.

### Bucket 2: Evaluator and Judge Bugs
- None.
- `judge_only_failures` is empty (`[]`).
- Both LLM judges (`trajectory_quality` and `response_quality`) passed `5/5`.

### Bucket 3: Skill and Agent Memory Gaps
- None.
- The unified ISO-8601 due-date rule in `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/task_planner/SKILL.md` resolved the `groundedness` failure in `create_task_happy_path`.
- All five scenarios passed `groundedness`, `trajectory_match`, `tool_policy`, `efficiency_budget`, `trajectory_quality`, and `response_quality`.

### Bucket 4: Scenario Definition Issues
- None.
- All five scenarios in `evals/datasets/task_planner_flows.yaml` passed without modification.
