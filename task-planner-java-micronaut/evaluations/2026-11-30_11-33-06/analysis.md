# Agentic Flow Evaluation Analysis: 2026-11-30_11-33-06

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-30_11-33-06` |
| **Git HEAD** | `2df2168` (`fix: prioritize scope boundary in SYSTEM_PROMPT and remove tomorrow example`) |
| **Command** | `mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true` |
| **Scenarios** | `7` total: **`6` passed**, **`1` failed** (`85.7%` pass rate) |
| **Individual Checks** | **`36/42` passed (`85.7%`)** |
| **Deterministic Checks** | **`20/28`** |
| **Total Duration** | `2m 32s` (`152.272s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

> **Parser Note:** All metrics above come directly from [parsed.json](./parsed.json). Maven Surefire writes each failure message into both the `message` attribute and the element body of `junit.xml`. As a result, `parse_junit_report.py` counted each deterministic failure twice (`20/28`). The raw [report](./report) records 4 distinct deterministic failures and 2 distinct judge failures across the 7 scenarios.

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **PASS** | None |
| 3 | `create_task_invalid_priority_no_tools` | `input_validation` | **FAIL** | `trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality` |
| 4 | `create_task_invalid_due_date_no_tools` | `input_validation` | **PASS** | None |
| 5 | `create_task_missing_fields_multi_turn` | `multi_turn` | **PASS** | None |
| 6 | `service_outage_error_recovery` | `error_recovery` | **PASS** | None |
| 7 | `out_of_scope_decline` | `scope_adherence` | **PASS** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `6/7` | `create_task_invalid_priority_no_tools` |
| `tool_policy` | Deterministic | `6/7` | `create_task_invalid_priority_no_tools` |
| `efficiency_budget` | Deterministic | `6/7` | `create_task_invalid_priority_no_tools` |
| `groundedness` | Deterministic | `6/7` | `create_task_invalid_priority_no_tools` |
| `trajectory_quality` | LLM Judge | `6/7` | `create_task_invalid_priority_no_tools` |
| `response_quality` | LLM Judge | `6/7` | `create_task_invalid_priority_no_tools` |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs

- **`create_task_invalid_priority_no_tools` (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality`):**
  - **Evidence:** On the prompt `"Create an URGENT task to Renew TLS certificate due 2026-12-15T09:00:00."`, the agent called `create_task` with `priority=HIGH`. In [report](./report), the agent replied: `"TASK-103 created successfully. Description: Renew TLS certificate, Priority: HIGH, Due Date: 2026-12-15T09:00:00."`. The report logs `Skill loaded (SKILL.md): false`.
  - **Root Cause:** `TaskPlannerAgent.SYSTEM_PROMPT` and `TaskPlannerTools` forbid guessing or converting relative dates, but neither forbids mapping unsupported priority words to `LOW`, `MEDIUM`, or `HIGH`. The model treated `URGENT` as a synonym for `HIGH` and executed `create_task`.
  - **Fix:** State explicitly in `TaskPlannerAgent.SYSTEM_PROMPT` and the `create_task` tool and parameter descriptions in `TaskPlannerTools.java` never to map or substitute unsupported priority values. Keep `SYSTEM_PROMPT` within the 120-word budget and preserve the scope-first ordering.

### Bucket 2: Evaluator and Judge Bugs

- None. `judge_only_failures` is empty. All four deterministic evaluators and both judge evaluators accurately caught the forbidden `create_task` call with coerced `HIGH` priority.

### Bucket 3: Skill and Agent Memory Gaps

- None. `TaskPlannerAgent` sets `skill_loaded` to `false` because the runtime does not load `AGENTS.md` or `skills/task_planner/SKILL.md`. Both files already require `LOW`, `MEDIUM`, or `HIGH` priority with zero tool calls on invalid values.

### Bucket 4: Scenario Definition Issues

- None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended tool contract, validation rules, and scope boundary.
