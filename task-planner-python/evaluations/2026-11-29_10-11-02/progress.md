# Evaluation Progress Report: 2026-11-29_10-11-02 (Baseline)

## 1. Overall Verdict

- **Summary:** Baseline run with no prior evaluation in `evaluations/`: `3/5` scenarios passed (`60.0%`), and `22/30` individual checks passed (`73.3%`).
- **Key Wins:** All three core scenarios (`list_tasks_happy_path`, `create_task_happy_path`, and `create_task_missing_fields_no_tools`) passed every deterministic and judge check (`6/6` each).
- **Regressions and Remaining Gaps:** Both relative-date scenarios (`create_task_relative_date_tomorrow` and `create_task_relative_date_next_monday`) failed (`2/6` checks each) because the agent has no clock or relative-date tool.

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`2026-11-29_10-11-02`) | Previous | Current (`2026-11-29_10-11-02`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `3/5 (60.0%)` | None | **`3/5 (60.0%)`** | Baseline |
| **Individual Checks** | `22/30 (73.3%)` | None | **`22/30 (73.3%)`** | Baseline |
| **Wall-Clock Time** | `2m 58s` | None | **`2m 58s`** | Baseline |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | None | `3/5 (60.0%)` | Baseline |
| `tool_policy` | None | `5/5 (100.0%)` | Baseline |
| `efficiency_budget` | None | `5/5 (100.0%)` | Baseline |
| `groundedness` | None | `3/5 (60.0%)` | Baseline |
| `trajectory_quality` (Judge) | None | `3/5 (60.0%)` | Baseline |
| `response_quality` (Judge) | None | `3/5 (60.0%)` | Baseline |

---

## 3. Scenario-by-Scenario Status

| Scenario | Previous | Current (`2026-11-29_10-11-02`) | Status |
| :--- | :---: | :---: | :--- |
| `list_tasks_happy_path` | None | **PASS** | Baseline pass |
| `create_task_happy_path` | None | **PASS** | Baseline pass |
| `create_task_missing_fields_no_tools` | None | **PASS** | Baseline pass |
| `create_task_relative_date_tomorrow` | None | **FAIL** | Baseline gap |
| `create_task_relative_date_next_monday` | None | **FAIL** | Baseline gap |

---

## 4. Assessment of Current HEAD Commit

1. **`d808c38` (`test(scenarios): add deterministic relative-date task creation scenarios`):** Valid eval-first baseline. The two new relative-date scenarios fail cleanly in `report` because the agent lacks a clock and deterministic date resolver.
