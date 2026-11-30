# Evaluation Progress Report: 2026-11-29_10-46-45 Compared with 2026-11-29_10-25-27

## 1. Overall Verdict

- **Summary:** Net improvement: `5/5` compared with `4/5` scenarios, and `30/30` compared with `29/30` checks.
- **Key Wins:** `create_task_happy_path` moved from FAIL (`5/6` checks) to PASS (`6/6` checks). All five scenarios passed every deterministic evaluator and both Large Language Model (LLM) judges (`30/30` checks, `100.0%`). Wall-clock duration dropped by `21s` (`3m 09s` compared with `3m 30s`).
- **Regressions and Remaining Gaps:** Zero regressions and zero remaining failures occurred in this run.

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`2026-11-29_10-11-02`) | Previous (`2026-11-29_10-25-27`) | Current (`2026-11-29_10-46-45`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `3/5 (60.0%)` | `4/5 (80.0%)` | **`5/5 (100.0%)`** | `+1 (+20.0 pp)` |
| **Individual Checks** | `22/30 (73.3%)` | `29/30 (96.7%)` | **`30/30 (100.0%)`** | `+1 (+3.3 pp)` |
| **Wall-Clock Time** | `2m 58s` | `3m 30s` | **`3m 09s`** | `-21s` |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `tool_policy` | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `efficiency_budget` | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `groundedness` | `4/5 (80.0%)` | `5/5 (100.0%)` | `+1 (+20.0 pp)` |
| `trajectory_quality` (Judge) | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `response_quality` (Judge) | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |

---

## 3. Scenario-by-Scenario Diff

| Scenario | Previous (`2026-11-29_10-25-27`) | Current (`2026-11-29_10-46-45`) | Impact of Last Changes |
| :--- | :---: | :---: | :--- |
| `list_tasks_happy_path` | PASS | PASS | Stable |
| `create_task_happy_path` | FAIL | PASS | **Fixed** (`5/6` to `6/6`) |
| `create_task_missing_fields_no_tools` | PASS | PASS | Stable |
| `create_task_relative_date_tomorrow` | PASS | PASS | Stable |
| `create_task_relative_date_next_monday` | PASS | PASS | Stable |

---

## 4. Assessment of Each Commit

1. **`5a4e8d0` (`fix: unify ISO-8601 due date rule in SYSTEM_PROMPT and add grounding test`):** Clean win. The unified rule in `SYSTEM_PROMPT` required exact ISO-8601 due dates in every task confirmation reply. `create_task_happy_path` passed `groundedness`, and `tests/test_eval_framework.py` locked in the offline regression check.
2. **`382b8fc` (`docs(skills): unify ISO-8601 due date confirmation rule in AGENTS and SKILL`):** Clean win. `AGENTS.md` and `skills/task_planner/SKILL.md` removed the prose-date ambiguity and aligned with `SYSTEM_PROMPT`. All five scenarios passed `6/6` checks (`30/30` total) with zero regressions.
