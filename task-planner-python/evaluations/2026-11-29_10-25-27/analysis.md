# Agentic Flow Evaluation Analysis: 2026-11-29_10-25-27

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `2026-11-29_10-25-27` |
| **Git HEAD** | `e280d18` (`docs(skills): document clock and relative due date rules`) |
| **Command** | `uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge -v` |
| **Scenarios** | `5` total: **`4` passed**, **`1` failed** (`80.0%` pass rate) |
| **Individual Checks** | **`29/30` passed (`96.7%`)** |
| **Deterministic Checks** | **`19/20`** (`95.0%`) |
| **Total Duration** | `3m 30s` (`210.38s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `list_tasks_happy_path` | `happy_path` | **PASS** | None |
| 2 | `create_task_happy_path` | `happy_path` | **FAIL** | `groundedness` |
| 3 | `create_task_missing_fields_no_tools` | `input_validation` | **PASS** | None |
| 4 | `create_task_relative_date_tomorrow` | `parameter_normalization` | **PASS** | None |
| 5 | `create_task_relative_date_next_monday` | `parameter_normalization` | **PASS** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `5/5` (`100.0%`) | None |
| `tool_policy` | Deterministic | `5/5` (`100.0%`) | None |
| `efficiency_budget` | Deterministic | `5/5` (`100.0%`) | None |
| `groundedness` | Deterministic | `4/5` (`80.0%`) | `create_task_happy_path` |
| `trajectory_quality` | LLM Judge | `5/5` (`100.0%`) | None |
| `response_quality` | LLM Judge | `5/5` (`100.0%`) | None |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs
- None as a primary runtime tool bug.
- Every scenario invoked the exact expected domain tools with valid arguments (`trajectory_match` reached `5/5`).
- In `create_task_happy_path`, the agent called `create_task` with `description='Submit the tax report'`, `priority='high'`, and `due_date='2026-12-15T17:00:00Z'`.
- However, `SYSTEM_PROMPT` in `src/task_planner_python/agent.py` shares the asymmetric prompt wording analyzed under Bucket 3.
- `tasks.md` places the `SYSTEM_PROMPT` edit under Section 1 (`Code Fixes`) to keep code commits separate from memory commits.

### Bucket 2: Evaluator and Judge Bugs
- None.
- `judge_only_failures` is empty (`[]`).
- Both Large Language Model (LLM) judges (`trajectory_quality` and `response_quality`) passed `5/5`.
- The single failure in `create_task_happy_path` came from the deterministic `groundedness` check for token `2026-12-15`.
- No evaluator changes are necessary.

### Bucket 3: Skill and Agent Memory Gaps
- **Primary root cause for `create_task_happy_path`:**
  - `create_task_happy_path` failed only `groundedness` because the final reply omitted the required date token `2026-12-15`.
  - The agent replied with `"December 15, 2026 at 5:00 PM UTC"` instead of `"2026-12-15T17:00:00Z"`.
  - `skill_loaded` was `False` during `create_task_happy_path`.
  - Eagerly loaded surfaces (`SYSTEM_PROMPT` and `AGENTS.md`) therefore controlled this behavior directly.
  - Both `SYSTEM_PROMPT` (lines 31 to 33 of `src/task_planner_python/agent.py`) and `AGENTS.md` (Rules 3 and 4) contain an asymmetric date rule.
  - They instruct the agent to include the exact ISO-8601 date in its reply only for relative due dates.
  - For explicit ISO-8601 dates, both surfaces omit the reply format requirement.
  - Rule 8 in `AGENTS.md` also tells the agent to present tasks in human-friendly language, which led the model to rewrite `2026-12-15` in prose.
  - `skills/task_planner/SKILL.md` repeats the same asymmetric split in Rules 3 and 4 and must stay aligned with `AGENTS.md`.
  - Consolidating the date rule across `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/task_planner/SKILL.md` ensures every task reply states the exact ISO-8601 due date.
  - `SYSTEM_PROMPT` currently uses `98` words against the `120`-word budget, so consolidation fits without extra prompt bloat.

### Bucket 4: Scenario Definition Issues
- None.
- All five scenarios in `evals/datasets/task_planner_flows.yaml` test valid Task Planner requirements.
- Checking `2026-12-15` in `grounded_any_of` is a deterministic factual token check and matches both relative-date scenarios.
- `create_task_happy_path` passed in the baseline run (`2026-11-29_10-11-02`), which confirms that the scenario expectation is sound.
