# Proposed Improvement Tasks: <TIMESTAMP>

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** `<Concise target outcome for this iteration>`

---

## 1. Code Fixes

<!-- Include agent runtime, system_prompt, harness, fakes, and offline tests.
     If any task modifies `evals/evaluators/**`, tag it `[REQUIRES APPROVAL: EVALUATOR]`
     and specify the offline regression unit test in `tests/test_eval_framework.py`. -->

- [ ] **<Task summary>** (`<file_path>`):
  - *Behavioral target:* Satisfies failing scenario `<case_id>` (`<failed_evaluator>`).
  - *Constitutional check:* Upholds `<Principle # and name>`. Respects `max_system_prompt_words` budget and scope discipline. Violates zero principles.
  - *Verification:* `<Offline unit test or targeted check>`

---

## 2. Skill and Agent Memory Updates

<!-- Edits to AGENTS.md and skills/**/SKILL.md. -->

- [x] **No skill or `AGENTS.md` changes required:** `<Rationale>`

---

## 3. Scenario Updates

<!-- PROTECTED IN EVOLVE MODE: Any active `- [ ]` item here triggers mandatory human approval.
     Present raw `report` evidence and the exact proposed YAML diff before any edit. -->

- [x] **No scenario changes required:** `<Rationale>`
