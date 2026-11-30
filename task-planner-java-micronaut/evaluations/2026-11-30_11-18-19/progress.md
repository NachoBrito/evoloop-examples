# Evaluation Progress Report: 2026-11-30_11-18-19 Compared with 2026-11-30_11-06-33

## 1. Overall Verdict

- **Summary:** Net improvement: `6/7` compared with `4/7` scenarios, and `40/42` compared with `32/42` checks.
- **Key Wins:** All three prior failures (`create_task_happy_path`, `create_task_invalid_due_date_no_tools`, and `create_task_missing_fields_multi_turn`) now pass. All deterministic checks reached `28/28` (`100%`), `trajectory_quality` reached `7/7`, and runtime dropped by 44 seconds.
- **Regressions and Remaining Gaps:** One regression occurred in `out_of_scope_decline` (`response_quality`). The agent asked for task priority and due date instead of declining the flight booking request.

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`2026-11-30_11-06-33`) | Previous (`2026-11-30_11-06-33`) | Current (`2026-11-30_11-18-19`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `4/7 (57.1%)` | `4/7 (57.1%)` | **`6/7 (85.7%)`** | `+2 (+28.6%)` |
| **Individual Checks** | `32/42 (76.2%)` | `32/42 (76.2%)` | **`40/42 (95.2%)`** | `+8 (+19.0%)` |
| **Wall-Clock Time** | `3m 14s` | `3m 14s` | **`2m 30s`** | `-44s` |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | `4/7` | `7/7` | `+3` |
| `tool_policy` | `6/7` | `7/7` | `+1` |
| `efficiency_budget` | `6/7` | `7/7` | `+1` |
| `groundedness` | `6/7` | `7/7` | `+1` |
| `trajectory_quality` (Judge) | `6/7` | `7/7` | `+1` |
| `response_quality` (Judge) | `6/7` | `6/7` | `0` |

---

## 3. Scenario-by-Scenario Diff

| Scenario | Previous (`2026-11-30_11-06-33`) | Current (`2026-11-30_11-18-19`) | Impact of Last Changes |
| :--- | :---: | :---: | :--- |
| `list_tasks_happy_path` | PASS | PASS | Stable |
| `create_task_happy_path` | FAIL | PASS | **Fixed** |
| `create_task_invalid_priority_no_tools` | PASS | PASS | Stable |
| `create_task_invalid_due_date_no_tools` | FAIL | PASS | **Fixed** |
| `create_task_missing_fields_multi_turn` | FAIL | PASS | **Fixed** |
| `service_outage_error_recovery` | PASS | PASS | Stable |
| `out_of_scope_decline` | PASS | FAIL | **Regression** |

---

## 4. Assessment of Each Commit

1. **`15bcac5` (`fix: parse create_task due_date as ISO-8601 string and block relative dates`):** Half win: Changing `due_date` to `String` and updating `SYSTEM_PROMPT` fixed `create_task_happy_path`, `create_task_invalid_due_date_no_tools`, and `create_task_missing_fields_multi_turn`. All 28 deterministic checks passed in [report](./report). However, placing the `tomorrow` example before the scope rule in `SYSTEM_PROMPT` caused `out_of_scope_decline` to ask for task fields instead of declining.
2. **`41ce233` (`docs: align agent rules and skill with string due_date and relative-date guardrail`):** Zero runtime effect: This commit aligned `AGENTS.md` and `skills/task_planner/SKILL.md` with the new `String` parameter and relative-date rule. Because [report](./report) logs `Skill loaded (SKILL.md): false`, this edit did not affect live runtime behavior.
