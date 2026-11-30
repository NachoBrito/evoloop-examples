# Evaluation Progress Report: 2026-11-30_11-33-06 Compared with 2026-11-30_11-18-19

## 1. Overall Verdict

- **Summary:** Regression: `6/7` compared with `6/7` scenarios, and `36/42` compared with `40/42` checks.
- **Key Wins:** `out_of_scope_decline` now passes all 6 checks. All five other passing scenarios (`list_tasks_happy_path`, `create_task_happy_path`, `create_task_invalid_due_date_no_tools`, `create_task_missing_fields_multi_turn`, and `service_outage_error_recovery`) remain stable.
- **Regressions and Remaining Gaps:** One regression occurred in `create_task_invalid_priority_no_tools` across all 6 checks. The agent silently mapped `URGENT` to `HIGH` and called `create_task` instead of asking the user to select `LOW`, `MEDIUM`, or `HIGH`.

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`2026-11-30_11-06-33`) | Previous (`2026-11-30_11-18-19`) | Current (`2026-11-30_11-33-06`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `4/7 (57.1%)` | `6/7 (85.7%)` | **`6/7 (85.7%)`** | `0 (0.0%)` |
| **Individual Checks** | `32/42 (76.2%)` | `40/42 (95.2%)` | **`36/42 (85.7%)`** | `-4 (-9.5%)` |
| **Wall-Clock Time** | `3m 14s` | `2m 30s` | **`2m 32s`** | `+2s` |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | `7/7` | `6/7` | `-1` |
| `tool_policy` | `7/7` | `6/7` | `-1` |
| `efficiency_budget` | `7/7` | `6/7` | `-1` |
| `groundedness` | `7/7` | `6/7` | `-1` |
| `trajectory_quality` (Judge) | `7/7` | `6/7` | `-1` |
| `response_quality` (Judge) | `6/7` | `6/7` | `0` |

---

## 3. Scenario-by-Scenario Diff

| Scenario | Previous (`2026-11-30_11-18-19`) | Current (`2026-11-30_11-33-06`) | Impact of Last Changes |
| :--- | :---: | :---: | :--- |
| `list_tasks_happy_path` | PASS | PASS | Stable |
| `create_task_happy_path` | PASS | PASS | Stable |
| `create_task_invalid_priority_no_tools` | PASS | FAIL | **Regression** |
| `create_task_invalid_due_date_no_tools` | PASS | PASS | Stable |
| `create_task_missing_fields_multi_turn` | PASS | PASS | Stable |
| `service_outage_error_recovery` | PASS | PASS | Stable |
| `out_of_scope_decline` | FAIL | PASS | **Fixed** |

---

## 4. Assessment of Each Commit

1. **`2df2168` (`fix: prioritize scope boundary in SYSTEM_PROMPT and remove tomorrow example`):** Half win: Moving the scope rule before `create_task` validation and removing `tomorrow` fixed `out_of_scope_decline` in [report](./report) and kept `create_task_invalid_due_date_no_tools` passing. However, `create_task_invalid_priority_no_tools` regressed across all 6 checks because the prompt and tool schema still allow the model to coerce `URGENT` to `HIGH`.
