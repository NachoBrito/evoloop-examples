# Evaluation Progress Report: <CURRENT_TS> Compared with <PREV_TS>

## 1. Overall Verdict

- **Summary:** `<Net improvement, regression, or plateau>`: `<cur_passed>/<total>` compared with `<prev_passed>/<total>` scenarios, and `<cur_checks>/<checks_total>` compared with `<prev_checks>/<checks_total>` checks.
- **Key Wins:** ...
- **Regressions and Remaining Gaps:** ...

---

## 2. High-Level Metric Comparison

| Metric | Baseline (`<BASE_TS>`) | Previous (`<PREV_TS>`) | Current (`<CURRENT_TS>`) | Delta (Against Previous) |
| :--- | :---: | :---: | :---: | :---: |
| **Scenarios Passed** | `<B>` | `<P>` | **`<C>`** | `<DELTA>` |
| **Individual Checks** | `<B>` | `<P>` | **`<C>`** | `<DELTA>` |
| **Wall-Clock Time** | `<B>` | `<P>` | **`<C>`** | `<DELTA>` |

### Evaluator Pass Rate Comparison

| Evaluator | Previous | Current | Delta |
| :--- | :---: | :---: | :---: |
| `trajectory_match` | `<P>` | `<C>` | `<D>` |
| `tool_policy` | `<P>` | `<C>` | `<D>` |
| `efficiency_budget` | `<P>` | `<C>` | `<D>` |
| `groundedness` | `<P>` | `<C>` | `<D>` |
| `trajectory_quality` (Judge) | `<P>` | `<C>` | `<D>` |
| `response_quality` (Judge) | `<P>` | `<C>` | `<D>` |

---

## 3. Scenario-by-Scenario Diff

| Scenario | Previous (`<PREV_TS>`) | Current (`<CURRENT_TS>`) | Impact of Last Changes |
| :--- | :---: | :---: | :--- |
| `<case_id>` | PASS or FAIL | PASS or FAIL | Stable, **Fixed**, or **Regression** |

---

## 4. Assessment of Each Commit

1. **`<SHORT_SHA>` (`<commit subject>`):** `<Clean win, Half win, Zero runtime effect, or Regression>`: concrete evidence from `report`.
