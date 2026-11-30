# Proposed Improvement Tasks: 2026-11-29_10-25-27

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** Recover the `groundedness` regression in `create_task_happy_path` and reach `5/5` scenarios (`30/30` checks) by unifying the ISO-8601 due-date confirmation rule across eagerly loaded prompts and skill memory.

---

## 1. Code Fixes

<!-- Include agent runtime, system_prompt, harness, fakes, and offline tests.
     If any task modifies `evals/evaluators/**`, tag it `[REQUIRES APPROVAL: EVALUATOR]`
     and specify the offline regression unit test in `tests/test_eval_framework.py`. -->

- [x] **Consolidate the ISO-8601 due-date reply rule in `SYSTEM_PROMPT`** (`src/task_planner_python/agent.py`):
  - *Behavioral target:* Satisfies failing scenario `create_task_happy_path` (`groundedness`) while preserving all four passing scenarios.
  - *Action:* Replace the relative-date-only reply wording with one unified rule that requires stating the exact ISO-8601 due date from tool outputs in every task confirmation reply (explicit or relative). Keep `SYSTEM_PROMPT` within `120` words.
  - *Constitutional check:* Upholds Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution), Principle 5 (Context, Prompt, and Attention Budget), Principle 7 (Transparent, Deletable Agent Flows), and Principle 10 (Traceable Atomic Commits and Fast Rollback). Respects `max_system_prompt_words` (`<= 120` words). Violates zero principles.
  - *Verification:* Confirm `test_system_prompt_respects_word_budget` passes and `SYSTEM_PROMPT` states the unified ISO-8601 reply rule cleanly.

- [x] **Add an offline regression test for `create_task_happy_path` ISO-8601 grounding** (`tests/test_eval_framework.py`):
  - *Behavioral target:* Locks in offline verification for `create_task_happy_path` (`groundedness`).
  - *Action:* Add a unit test verifying that `create_task_happy_path` fails `groundedness` when a reply formats the date as `December 15, 2026` and passes when the reply contains `2026-12-15T17:00:00Z`.
  - *Constitutional check:* Upholds Principle 1 (Evals Before Features and Anti-Reward-Hacking), Principle 4 (Deterministic First, Probabilistic Where Necessary), and Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands). Violates zero principles.
  - *Verification:* Run `uv run pytest` and confirm 100% offline pass rate within `30` seconds.

---

## 2. Skill and Agent Memory Updates

<!-- Edits to AGENTS.md and skills/**/SKILL.md. -->

- [x] **Unify the ISO-8601 due-date confirmation rule in `AGENTS.md` and `skills/task_planner/SKILL.md`** (`AGENTS.md`, `skills/task_planner/SKILL.md`):
  - *Behavioral target:* Satisfies failing scenario `create_task_happy_path` (`groundedness`) when `skill_loaded` is `False` or `True`.
  - *Action:* Update eagerly loaded `AGENTS.md` (Rules 3, 4, and 8) so every task confirmation and task listing states the exact ISO-8601 due date from tool outputs while keeping wording concise. Mirror the exact same unified rule in `skills/task_planner/SKILL.md` (Rules 3 and 4, Workflow step 4, and Response Examples).
  - *Constitutional check:* Upholds Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution), Principle 5 (Context, Prompt, and Attention Budget), and Principle 10 (Traceable Atomic Commits and Fast Rollback). Audited `skill_loaded` (`False`), so the primary edit updates eagerly loaded `AGENTS.md` alongside `skills/task_planner/SKILL.md`. Violates zero principles.
  - *Verification:* Verify wording alignment across `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/task_planner/SKILL.md`, and confirm zero duplicate rules.

---

## 3. Scenario Updates

<!-- PROTECTED IN EVOLVE MODE: Any active `- [ ]` item here triggers mandatory human approval.
     Present raw `report` evidence and the exact proposed YAML diff before any edit. -->

- [x] **No scenario changes required:** All five scenarios in `evals/datasets/task_planner_flows.yaml` remain valid and protected under Principle 1 (Evals Before Features and Anti-Reward-Hacking).
