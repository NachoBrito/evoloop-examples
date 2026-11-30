# Agentic Flow Evaluation Analysis: <TIMESTAMP>

## 1. Execution Summary and Metrics

| Metric | Value |
| :--- | :--- |
| **Timestamp** | `<TIMESTAMP>` |
| **Git HEAD** | `<SHORT_SHA>` (`<COMMIT_SUBJECT>`) |
| **Command** | `<COMMAND>` |
| **Scenarios** | `<TOTAL>` total: **`<PASSED>` passed**, **`<FAILED>` failed** (`<PASS_PCT>%` pass rate) |
| **Individual Checks** | **`<CHECKS_PASSED>/<CHECKS_TOTAL>` passed (`<CHECKS_PCT>%`)** |
| **Deterministic Checks** | **`<DET_PASSED>/<DET_TOTAL>`** |
| **Total Duration** | `<DURATION_HUMAN>` (`<DURATION_SECONDS>s`) |
| **Raw Output** | [report](./report) |
| **Progress Comparison** | [progress.md](./progress.md) |
| **Proposed Tasks** | [tasks.md](./tasks.md) |

### Scenario Breakdown

| # | Scenario | Category | Status | Failed Evaluators |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `<case_id>` | `<category>` | **PASS or FAIL** | None |

### Evaluator Pass Rates

| Evaluator | Type | Pass Rate | Failed Scenarios |
| :--- | :--- | :---: | :--- |
| `trajectory_match` | Deterministic | `<X/N>` | None |
| `tool_policy` | Deterministic | `<X/N>` | None |
| `efficiency_budget` | Deterministic | `<X/N>` | None |
| `groundedness` | Deterministic | `<X/N>` | None |
| `trajectory_quality` | LLM Judge | `<X/N>` | None |
| `response_quality` | LLM Judge | `<X/N>` | None |

---

## 2. Root-Cause Analysis (Four-Bucket Triage)

> Assign every failing scenario to one primary bucket. Check `skill_loaded` and inspect judge-formatted inputs whenever all deterministic checks pass and only a judge fails.

### Bucket 1: Code, Harness, and Agent Runtime Bugs
- None (or list specific case IDs, evidence from `report`, and the root cause)

### Bucket 2: Evaluator and Judge Bugs
- None (or list specific case IDs, the exact formatted-input defect, and the required offline unit test)

### Bucket 3: Skill and Agent Memory Gaps
- None (or list specific case IDs, `skill_loaded` status, and the missing or ambiguous rule)

### Bucket 4: Scenario Definition Issues
- None (or list specific case IDs and objective evidence that proves a scenario defect instead of an agent bug)
