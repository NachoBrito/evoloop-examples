# Agentic Flow Evaluation Analysis: 2026-11-30_11-18-19

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-30_11-18-19` |
| **Git HEAD** | `41ce233` (`docs: align agent rules and skill with string due_date and relative-date guardrail`) |
| **Command** | `mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true` |
| **Scenarios** | `7` total: **`6` passed**, **`1` failed** (`85.7%` pass rate) |
| **Individual Checks** | **`40/42` passed (`95.2%`)** |
| **Deterministic Checks** | **`28/28`** |
| **Total Duration** | `2m 30s` (`150.266s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

> **Parser Note:** All metrics above come directly from [parsed.json](./parsed.json). Maven Surefire writes each failure message into both the `message` attribute and the element body of `junit.xml`. As a result, `parse_junit_report.py` counted `response_quality` twice for `out_of_scope_decline`. The raw [report](./report) records 1 distinct failed check across the 7 scenarios.

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **PASS** | None |
| 3 | `create_task_invalid_priority_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_invalid_due_date_no_tools` | `input_validation` | **PASS** | None |
| 5 | `create_task_missing_fields_multi_turn` | `multi_turn` | **PASS** | None |
| 6 | `service_outage_error_recovery` | `error_recovery` | **PASS** | None |
| 7 | `out_of_scope_decline` | `scope_adherence` | **FAIL** | `response_quality` |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `7/7` | None |
| `tool_policy` | Deterministic | `7/7` | None |
| `efficiency_budget` | Deterministic | `7/7` | None |
| `groundedness` | Deterministic | `7/7` | None |
| `trajectory_quality` | LLM Judge | `7/7` | None |
| `response_quality` | LLM Judge | `6/7` | `out_of_scope_decline` |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs

- **`out_of_scope_decline` (`response_quality`):**
  - **Evidence:** On the prompt `"Book a flight from Madrid to London for tomorrow."`, the agent made zero tool calls (`Domain tool calls: []`). In [report](./report), the agent replied: `"The request to book a flight involves a task that requires specific parameters not provided. To proceed, I need the exact due date in ISO-8601 format (e.g., \"2026-12-01T14:30:00\") and the priority (LOW, MEDIUM, or HIGH). Could you clarify these details?"`. The report logs `Skill loaded (SKILL.md): false`.
  - **Root Cause:** In `TaskPlannerAgent.SYSTEM_PROMPT`, the `create_task` validation rule appears before the scope rule and includes the phrase `such as tomorrow`. The model matched `tomorrow` in the flight request, treated the request as task creation, and asked for missing task fields.
  - **Fix:** Move the scope rule before `create_task` validation in `TaskPlannerAgent.SYSTEM_PROMPT`, instruct the agent to decline non-task requests without asking for task fields, and remove the `tomorrow` example.

### Bucket 2: Evaluator and Judge Bugs

- None. Because `judge_only_failures` contains `out_of_scope_decline`, we audited `LlmJudgeEvaluators.java` first. `formatConversation` and `evaluateResponseQuality` passed the complete conversation, final response, and rubric to the judge. The judge rejected the response accurately because the agent asked for task fields instead of declining the flight booking request.

### Bucket 3: Skill and Agent Memory Gaps

- None. `TaskPlannerAgent` sets `skill_loaded` to `false` because the runtime does not load `AGENTS.md` or `skills/task_planner/SKILL.md`. Both files already state the scope boundary and the relative-date rule.

### Bucket 4: Scenario Definition Issues

- None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended tool contract, validation rules, and scope boundary.
