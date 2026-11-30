# Proposed Improvement Tasks: 2026-11-30_11-18-19

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** Restore `out_of_scope_decline` without regressing `create_task_invalid_due_date_no_tools` so all 7 live scenarios pass.

---

## 1. Code Fixes

- [x] **Prioritize the scope rule in `SYSTEM_PROMPT` and remove the `tomorrow` example** (`src/main/java/com/example/taskplanner/TaskPlannerAgent.java`):
  - Move the scope boundary rule immediately after the role sentence in `TaskPlannerAgent.SYSTEM_PROMPT`.
  - State that the assistant only lists tasks or creates tasks.
  - Instruct the assistant to decline external requests politely with zero tool calls and without asking for task fields.
  - Keep the prohibition against guessing or converting relative or vague dates into timestamps.
  - Remove the literal phrase `such as tomorrow or next Tuesday afternoon` from `TaskPlannerAgent.SYSTEM_PROMPT`.
  - Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= 120` words, target 60 to 100 words).
  - *Behavioral target:* Satisfies `out_of_scope_decline` (`response_quality`) while preserving `create_task_invalid_due_date_no_tools` and all other scenarios.
  - *Constitutional check:* Upholds Principle 5 (Context, Prompt, and Attention Budget) and Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution). Violates zero principles.
  - *Verification:* Run `mvn test` and verify `systemPromptRespectsWordBudget` passes. Then run targeted live checks on `out_of_scope_decline` and `create_task_invalid_due_date_no_tools`.

- [x] **Add an offline prompt-structure regression test** (`src/test/java/com/example/taskplanner/evals/EvalFrameworkTest.java`):
  - Add a unit test asserting that `TaskPlannerAgent.SYSTEM_PROMPT` places the scope-decline rule before the `create_task` validation rule.
  - Assert that `TaskPlannerAgent.SYSTEM_PROMPT` forbids guessing relative dates without embedding the word `tomorrow`.
  - *Behavioral target:* Prevents regressions in `out_of_scope_decline` and `create_task_invalid_due_date_no_tools`.
  - *Constitutional check:* Upholds Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands) and Principle 5 (Context, Prompt, and Attention Budget). Violates zero principles.
  - *Verification:* Run `mvn test` and confirm 100% pass.

---

## 2. Skill and Agent Memory Updates

None. Both `AGENTS.md` and `skills/task_planner/SKILL.md` already document the scope boundary and the relative-date rule. `TaskPlannerAgent` does not load either file at runtime.

---

## 3. Scenario Updates

None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended agent behavior and require zero edits.
