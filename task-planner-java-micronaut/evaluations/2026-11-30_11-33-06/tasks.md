# Proposed Improvement Tasks: 2026-11-30_11-33-06

Derived from [analysis.md](./analysis.md) and [progress.md](./progress.md) (raw output: [report](./report)).

**Goal:** Restore `create_task_invalid_priority_no_tools` while keeping `out_of_scope_decline` and all other scenarios passing so all 7 live scenarios pass.

---

## 1. Code Fixes

- [x] **Forbid silent priority mapping in `SYSTEM_PROMPT` and `create_task` tool metadata** (`src/main/java/com/example/taskplanner/TaskPlannerAgent.java`, `src/main/java/com/example/taskplanner/TaskPlannerTools.java`):
  - Consolidate the validation guardrail in `TaskPlannerAgent.SYSTEM_PROMPT` to forbid substituting or mapping unsupported priority labels to `LOW`, `MEDIUM`, or `HIGH`.
  - Keep the scope boundary rule before `create_task` validation and keep the prohibition against guessing or converting relative or vague dates.
  - Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= 120` words, target 60 to 100 words).
  - Update the `create_task` `@Tool` descriptions and `@P` priority annotation in `TaskPlannerTools.java` to require an exact user-supplied `LOW`, `MEDIUM`, or `HIGH` value and forbid mapping unsupported priority labels.
  - *Behavioral target:* Satisfies `create_task_invalid_priority_no_tools` (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality`) while preserving `out_of_scope_decline` and `create_task_invalid_due_date_no_tools`.
  - *Constitutional check:* Upholds Principle 5 (Context, Prompt, and Attention Budget), Principle 6 (Tools as Typed, Injectable Contracts), and Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution). Violates zero principles.
  - *Verification:* Run `mvn test` and confirm `systemPromptRespectsWordBudget` and `systemPromptPrioritizesScopeRuleAndAvoidsTomorrowExample` pass. Then run targeted live checks on `create_task_invalid_priority_no_tools`, `create_task_invalid_due_date_no_tools`, and `out_of_scope_decline`.

- [x] **Add an offline priority-guardrail regression test** (`src/test/java/com/example/taskplanner/evals/EvalFrameworkTest.java`):
  - Add a unit test asserting that `TaskPlannerAgent.SYSTEM_PROMPT` forbids substituting or mapping unsupported priority values.
  - Assert that the `create_task` `priority` parameter `@P` description in `TaskPlannerTools` forbids mapping unsupported priority labels.
  - *Behavioral target:* Prevents regressions in `create_task_invalid_priority_no_tools`.
  - *Constitutional check:* Upholds Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands) and Principle 6 (Tools as Typed, Injectable Contracts). Violates zero principles.
  - *Verification:* Run `mvn test` and confirm 100% pass.

---

## 2. Skill and Agent Memory Updates

None. Both `AGENTS.md` and `skills/task_planner/SKILL.md` already require `LOW`, `MEDIUM`, or `HIGH` priority with zero tool calls on invalid values. `TaskPlannerAgent` does not load either file at runtime.

---

## 3. Scenario Updates

None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the intended agent behavior and require zero edits.
