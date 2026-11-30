# Agentic Flow Evaluation Analysis: 2026-11-30_11-42-29

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-30_11-42-29` |
| **Git HEAD** | `9a470b2` (`fix: forbid silent priority mapping in SYSTEM_PROMPT and create_task metadata`) |
| **Command** | `mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true` |
| **Scenarios** | `7` total: **`7` passed**, **`0` failed** (`100.0%` pass rate) |
| **Individual Checks** | **`42/42` passed (`100.0%`)** |
| **Deterministic Checks** | **`28/28`** |
| **Total Duration** | `2m 55s` (`174.859s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **PASS** | None |
| 3 | `create_task_invalid_priority_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_invalid_due_date_no_tools` | `input_validation` | **PASS** | None |
| 5 | `create_task_missing_fields_multi_turn` | `multi_turn` | **PASS** | None |
| 6 | `service_outage_error_recovery` | `error_recovery` | **PASS** | None |
| 7 | `out_of_scope_decline` | `scope_adherence` | **PASS** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `7/7` | None |
| `tool_policy` | Deterministic | `7/7` | None |
| `efficiency_budget` | Deterministic | `7/7` | None |
| `groundedness` | Deterministic | `7/7` | None |
| `trajectory_quality` | LLM Judge | `7/7` | None |
| `response_quality` | LLM Judge | `7/7` | None |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs

- None. All seven scenarios passed with zero runtime, prompt, or harness failures.

### Bucket 2: Evaluator and Judge Bugs

- None. All four deterministic evaluators and both judge evaluators passed across all seven scenarios. The `judge_only_failures` list is empty.

### Bucket 3: Skill and Agent Memory Gaps

- None. All seven scenarios passed without changes to `AGENTS.md` or `skills/task_planner/SKILL.md`.

### Bucket 4: Scenario Definition Issues

- None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended behavior.
