# Agentic Flow Evaluation Analysis: 2026-11-30_11-06-33

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-30_11-06-33` |
| **Git HEAD** | `22a8115` (`feat: initial runnable evaluation-ready task_planner agent application`) |
| **Command** | `mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true` |
| **Scenarios** | `7` total: **`4` passed**, **`3` failed** (`57.1%` pass rate) |
| **Individual Checks** | **`32/42` passed (`76.2%`)** |
| **Deterministic Checks** | **`16/28`** |
| **Total Duration** | `3m 14s` (`193.933s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | None (baseline run) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

> **Parser Note:** All metrics above come directly from [parsed.json](./parsed.json). Maven Surefire writes each failure message into both the `message` attribute and the element body of `junit.xml`, so `parse_junit_report.py` counted duplicate failure lines. The raw [report](./report) records 8 distinct failed checks across the 3 failing scenarios.

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **FAIL** | `trajectory_match` |
| 3 | `create_task_invalid_priority_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_invalid_due_date_no_tools` | `input_validation` | **FAIL** | `trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality` |
| 5 | `create_task_missing_fields_multi_turn` | `multi_turn` | **FAIL** | `trajectory_match` |
| 6 | `service_outage_error_recovery` | `error_recovery` | **PASS** | None |
| 7 | `out_of_scope_decline` | `scope_adherence` | **PASS** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `4/7` | `create_task_happy_path`, `create_task_invalid_due_date_no_tools`, `create_task_missing_fields_multi_turn` |
| `tool_policy` | Deterministic | `6/7` | `create_task_invalid_due_date_no_tools` |
| `efficiency_budget` | Deterministic | `6/7` | `create_task_invalid_due_date_no_tools` |
| `groundedness` | Deterministic | `6/7` | `create_task_invalid_due_date_no_tools` |
| `trajectory_quality` | LLM Judge | `6/7` | `create_task_invalid_due_date_no_tools` |
| `response_quality` | LLM Judge | `6/7` | `create_task_invalid_due_date_no_tools` |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs

- **`create_task_happy_path` (`trajectory_match`) and `create_task_missing_fields_multi_turn` (`trajectory_match`):**
  - **Evidence:** In both scenarios, the agent called `create_task` with the correct task details and passed every other check. In [report](./report), the recorded `due_date` argument was `{date={year=2026, month=12, day=10}, time={hour=15, minute=0, second=0, nano=0}}` for `create_task_happy_path` and `{date={year=2026, month=12, day=20}, time={hour=10, minute=0, second=0, nano=0}}` for `create_task_missing_fields_multi_turn`. The scenarios expect ISO-8601 strings (`2026-12-10T15:00:00` and `2026-12-20T10:00:00`).
  - **Root Cause:** `TaskPlannerTools.createTask` declares `due_date` as `LocalDateTime`. LangChain4j generates a nested JSON object schema for `LocalDateTime` instead of a JSON string schema. Because the schema asks for nested `date` and `time` objects, the model sends a nested map instead of an ISO-8601 string.
  - **Fix:** Change `due_date` in `TaskPlannerTools.createTask` to `String` and parse it deterministically with `LocalDateTime.parse`.

- **`create_task_invalid_due_date_no_tools` (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality`):**
  - **Evidence:** On the prompt `"Create a MEDIUM task to Update onboarding guide due next Tuesday afternoon."`, the agent fabricated `2023-10-31T14:30:00`. It then called `create_task` and created `TASK-103`. The report logs `Skill loaded (SKILL.md): false`.
  - **Root Cause:** `TaskPlannerAgent.SYSTEM_PROMPT` tells the model to follow `AGENTS.md`, which the runtime does not load. The prompt requires `due_date` in `YYYY-MM-DDTHH:MM:SS` format, so the model converted `"next Tuesday afternoon"` into a guessed date. Neither `SYSTEM_PROMPT` nor the `create_task` tool description forbids guessing or converting relative dates.
  - **Fix:** Update `TaskPlannerAgent.SYSTEM_PROMPT` and the `create_task` tool description to require an explicit user-supplied `YYYY-MM-DDTHH:MM:SS` timestamp and forbid guessing or converting relative dates.

### Bucket 2: Evaluator and Judge Bugs

- None. Both `DeterministicEvaluators.java` and `LlmJudgeEvaluators.java` graded all seven scenarios accurately, with zero judge-only failures (`judge_only_failures: []`).

### Bucket 3: Skill and Agent Memory Gaps

- None as a primary root cause. The runtime sets `skill_loaded` to `false` because `TaskPlannerAgent` does not load `AGENTS.md` or `skills/task_planner/SKILL.md`. Editing those files alone will not fix live failures. Update `AGENTS.md` and `skills/task_planner/SKILL.md` in Section 2 only to keep documentation aligned with the updated `String` `due_date` contract and relative-date guardrail.

### Bucket 4: Scenario Definition Issues

- None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended tool contract and input-validation policy.
