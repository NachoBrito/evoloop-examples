# Evaluation Progress Report: 2026-11-29_10-25-27 Compared with 2026-11-29_10-11-02

## 1. Overall Verdict

- **Summary:** Net improvement: `4/5` compared with `3/5` scenarios, and `29/30` compared with `22/30` checks.
- **Key Wins:** Both relative-date scenarios (`create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday`) moved from FAIL (`2/6` checks each) to PASS (`6/6` checks each). All five scenarios passed `trajectory_match`, `tool_policy`, `efficiency_budget`, `trajectory_quality`, and `response_quality`.
- **Regressions and Remaining Gaps:** `create_task_happy_path` regressed from PASS (`6/6`) to FAIL (`5/6`) on `groundedness` only. The agent called `create_task` with the exact ISO-8601 date but replied with `"December 15, 2026 at 5:00 PM UTC"` instead of `"2026-12-15"`.

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`2026-11-29_10-11-02`) | Previous (`2026-11-29_10-11-02`) | Current (`2026-11-29_10-25-27`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `3/5 (60.0%)` | `3/5 (60.0%)` | **`4/5 (80.0%)`** | `+1 (+20.0 pp)` |
| **Individual Checks** | `22/30 (73.3%)` | `22/30 (73.3%)` | **`29/30 (96.7%)`** | `+7 (+23.4 pp)` |
| **Wall-Clock Time** | `2m 58s` | `2m 58s` | **`3m 30s`** | `+32s` |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | `3/5 (60.0%)` | `5/5 (100.0%)` | `+2 (+40.0 pp)` |
| `tool_policy` | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `efficiency_budget` | `5/5 (100.0%)` | `5/5 (100.0%)` | `0 (0.0 pp)` |
| `groundedness` | `3/5 (60.0%)` | `4/5 (80.0%)` | `+1 (+20.0 pp)` |
| `trajectory_quality` (Judge) | `3/5 (60.0%)` | `5/5 (100.0%)` | `+2 (+40.0 pp)` |
| `response_quality` (Judge) | `3/5 (60.0%)` | `5/5 (100.0%)` | `+2 (+40.0 pp)` |

---

## 3. Scenario-by-Scenario Diff

| Scenario | Previous (`2026-11-29_10-11-02`) | Current (`2026-11-29_10-25-27`) | Impact of Last Changes |
| :--- | :---: | :---: | :--- |
| `list_tasks_happy_path` | PASS | PASS | Stable |
| `create_task_happy_path` | PASS | FAIL | **Regression** (`groundedness` only) |
| `create_task_missing_fields_no_tools` | PASS | PASS | Stable |
| `create_task_relative_date_tomorrow` | FAIL | PASS | **Fixed** (`2/6` to `6/6`) |
| `create_task_relative_date_next_monday` | FAIL | PASS | **Fixed** (`2/6` to `6/6`) |

---

## 4. Assessment of Each Commit

1. **`121b226` (`fix: add clock and relative due date resolution tools`):** Half win (major net gain with one prompt wording gap). Adding `get_current_time` and `resolve_relative_due_date` fixed both relative-date scenarios and raised `trajectory_match`, `trajectory_quality`, and `response_quality` to `5/5`. However, `SYSTEM_PROMPT` scoped the ISO-8601 reply rule to relative due dates only and left explicit due dates unspecified.
2. **`e280d18` (`docs(skills): document clock and relative due date rules`):** Half win. The updated rules in `AGENTS.md` and `skills/task_planner/SKILL.md` supported deterministic relative-date resolution. However, `AGENTS.md` required the exact ISO-8601 date in replies only under Rule 3 (relative dates), omitted it under Rule 4 (explicit dates), and kept human-friendly formatting wording in Rule 8. That asymmetry caused the model to write `December 15, 2026` in `create_task_happy_path`.
