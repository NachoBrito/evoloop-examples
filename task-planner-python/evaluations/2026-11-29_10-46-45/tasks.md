# Proposed Improvement Tasks: 2026-11-29_10-46-45

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** Maintain the `5/5` scenario pass rate (`30/30` checks) with zero unrequested edits.

---

## 1. Code Fixes

<!-- Include agent runtime, system_prompt, harness, fakes, and offline tests.
     If any task modifies `evals/evaluators/**`, tag it `[REQUIRES APPROVAL: EVALUATOR]`
     and specify the offline regression unit test in `tests/test_eval_framework.py`. -->

- [x] **No code changes required:** All five scenarios and all `30/30` checks passed (`100.0%`). Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution) and Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands) require zero unrequested runtime or test edits.

---

## 2. Skill and Agent Memory Updates

<!-- Edits to AGENTS.md and skills/**/SKILL.md. -->

- [x] **No skill or `AGENTS.md` changes required:** `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/task_planner/SKILL.md` align cleanly and passed all `30/30` checks. Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution) and Principle 5 (Context, Prompt, and Attention Budget) prohibit unnecessary prompt edits.

---

## 3. Scenario Updates

<!-- PROTECTED IN EVOLVE MODE: Any active `- [ ]` item here triggers mandatory human approval.
     Present raw `report` evidence and the exact proposed YAML diff before any edit. -->

- [x] **No scenario changes required:** All five scenarios in `evals/datasets/task_planner_flows.yaml` passed and remain protected under Principle 1 (Evals Before Features and Anti-Reward-Hacking).
