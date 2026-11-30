---
name: evoloop-implement
description: Execute `evaluations/<timestamp>/tasks.md` section-by-section, enforce protected-path and evaluator-approval guards, add offline unit tests, run the offline pytest gate, make atomic commits with `Eval:` trailers, and check off completed items.
---

# Evoloop Implement

Apply tasks from the latest (or specified) `evaluations/<timestamp>/tasks.md` safely and atomically, with mechanical anti-reward-hacking guards and full git traceability.

## Writing Style Requirement

Before modifying any document or code file, read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`). Apply its Simplified Technical English rules to every document (`README.md`, `AGENTS.md`, `skills/**/SKILL.md`, `evaluations/<ts>/tasks.md`), YAML comment, code comment, docstring, Javadoc, and commit description you write or edit.

## Workflow

### Step 1: Load Context & Verify Governance
1. Read `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, and the target `evaluations/<ts>/tasks.md`.
2. Check whether `.evoloop/.evolve-lock` exists (indicating automated self-evolving mode).
3. Identify active (`- [ ]`) tasks in each section:
   - **Section 1: Code Fixes** (note any `[REQUIRES APPROVAL: EVALUATOR]` items targeting `evals/evaluators/**`)
   - **Section 2: Skill & Agent Memory Updates** (`AGENTS.md`, `skills/**`)
   - **Section 3: Scenario Updates** (`evals/datasets/**`)
4. **Hard Approval Gate:**
   - Never apply Section 3 (`Scenario Updates`) unless explicit human approval has been granted for this exact diff.
   - When `require_approval_for_evaluators: true` (default), never modify `evals/evaluators/**` without explicit human approval and a regression unit test in `tests/test_eval_framework.py`.

### Step 2: Apply Changes Group-by-Group
Process one section at a time so each group gets its own clean, traceable commit:

1. **Code Fixes:**
   - Respect `budgets.max_system_prompt_words` from `.evoloop/config.yaml` (refactor/consolidate instead of appending duplicate `NEVER` clauses).
   - Add or update offline unit tests in `tests/test_eval_framework.py` for any harness, adapter, or evaluator fix.
   - Stage only the files for this section.
2. **Skill & Agent Memory Updates:**
   - Keep `AGENTS.md` and `skills/**/SKILL.md` consistent and unambiguous (one concrete action per edge case).
   - Stage only the files for this section.
3. **Scenario Updates (only after explicit approval):**
   - Apply the approved YAML diff and re-run `validate_scenarios.py`.
   - Stage only the files for this section.

### Step 3: Run Scope Guard, Offline Test Gate, and Atomic Commit
For **each** section with staged changes, run `commit_section.py`, which automatically:
1. Invokes `check_scope.py` against `.evoloop/config.yaml` (blocking unauthorized edits to `protected_paths` or `evaluator_paths`).
2. Runs the offline test gate (`uv run pytest`).
3. Commits staged files with the mandatory `Eval: evaluations/<ts>/analysis.md` trailer.

```bash
uv run .agents/skills/evoloop-implement/scripts/commit_section.py \
  --config .evoloop/config.yaml \
  --eval-ref "evaluations/<ts>/analysis.md" \
  --message "fix: <concise description of section changes>"
```

Pass `--allow-evaluator-edits` or `--allow-scenario-edits` **ONLY** after explicit user approval.

### Step 4: Mark Completed Tasks
Update `evaluations/<ts>/tasks.md` by checking off `- [x]` for every completed task (and commit or include the checklist update cleanly).
