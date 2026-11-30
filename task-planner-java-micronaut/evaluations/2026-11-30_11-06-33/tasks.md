# Proposed Improvement Tasks: 2026-11-30_11-06-33

Derived from [analysis.md](./analysis.md) (baseline run, raw output: [report](./report)).

**Goal:** Fix the `create_task` `due_date` schema contract and block guessed relative dates so all 7 live scenarios pass.

---

## 1. Code Fixes

- [x] **Change `create_task` `due_date` parameter to an ISO-8601 `String` and parse it deterministically** (`src/main/java/com/example/taskplanner/TaskPlannerTools.java`, `src/main/java/com/example/taskplanner/TaskPlannerAgent.java`):
  - Change the `due_date` parameter of `TaskPlannerTools.createTask` from `LocalDateTime` to `String`.
  - Parse `due_date` with `LocalDateTime.parse` inside `TaskPlannerTools.createTask`, and return `"Error: Invalid due_date '<value>'. Use ISO-8601 format YYYY-MM-DDTHH:MM:SS."` when the value is null, blank, or unparseable.
  - Tighten the `@Tool` and `@P` descriptions on `create_task` to require an explicit user-supplied `YYYY-MM-DDTHH:MM:SS` string and forbid guessing or converting relative dates.
  - Simplify `TaskPlannerAgent.invokeCreateTask` to pass the `due_date` string directly to `tools.createTask`.
  - *Behavioral target:* Satisfies `create_task_happy_path` (`trajectory_match`), `create_task_missing_fields_multi_turn` (`trajectory_match`), and `create_task_invalid_due_date_no_tools` (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality`).
  - *Constitutional check:* Upholds Principle 4 (Deterministic First, Probabilistic Where Necessary), Principle 6 (Tools as Typed, Injectable Contracts), and Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution). Violates zero principles.
  - *Verification:* Run `mvn test` after adding the schema and date-parsing regression tests in `EvalFrameworkTest.java`.

- [x] **Tighten `SYSTEM_PROMPT` to require explicit user-supplied ISO-8601 timestamps** (`src/main/java/com/example/taskplanner/TaskPlannerAgent.java`):
  - Remove the unloaded `Follow AGENTS.md strictly.` phrase from `TaskPlannerAgent.SYSTEM_PROMPT`.
  - State clearly that the user must supply `due_date` in `YYYY-MM-DDTHH:MM:SS` format, and forbid guessing or converting relative or vague dates such as `tomorrow` or `next Tuesday afternoon`.
  - Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= 120` words, target 60 to 100 words).
  - *Behavioral target:* Satisfies `create_task_invalid_due_date_no_tools` (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`, `trajectory_quality`, `response_quality`).
  - *Constitutional check:* Upholds Principle 5 (Context, Prompt, and Attention Budget) and Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution). Violates zero principles.
  - *Verification:* Run `mvn test` and confirm `systemPromptRespectsWordBudget` passes.

- [x] **Add offline regression tests for the `create_task` string schema and date validation** (`src/test/java/com/example/taskplanner/evals/EvalFrameworkTest.java`):
  - Assert that `ToolSpecifications.toolSpecificationsFrom(TaskPlannerTools.class)` exposes `due_date` as a `JsonStringSchema` on `create_task`.
  - Assert that `TaskPlannerTools.createTask` parses a valid ISO-8601 string and returns an `Error:` message for blank or relative strings such as `"next Tuesday afternoon"`.
  - *Behavioral target:* Guards against regressions in `create_task_happy_path`, `create_task_missing_fields_multi_turn`, and `create_task_invalid_due_date_no_tools`.
  - *Constitutional check:* Upholds Principle 9 (Pinned Models, Fast Offline Gates, and Discoverable Commands) and Principle 1 (Evals Before Features and Anti-Reward-Hacking). Violates zero principles.
  - *Verification:* Run `mvn test` and confirm 100% pass.

---

## 2. Skill and Agent Memory Updates

- [x] **Align `AGENTS.md` and `skills/task_planner/SKILL.md` with the `String` `due_date` contract and relative-date guardrail** (`AGENTS.md`, `skills/task_planner/SKILL.md`):
  - Update the `create_task` tool signature in `AGENTS.md` to use `due_date: String`.
  - Add one explicit sentence in `AGENTS.md` and `skills/task_planner/SKILL.md` forbidding the agent from guessing or converting relative or vague dates into timestamps.
  - *Behavioral target:* Keeps repository rules aligned with `TaskPlannerAgent.SYSTEM_PROMPT` and `TaskPlannerTools.createTask` for `create_task_invalid_due_date_no_tools`, `create_task_happy_path`, and `create_task_missing_fields_multi_turn`. Because `skill_loaded` is `false` at runtime, Section 1 delivers the runtime fix.
  - *Constitutional check:* Upholds Principle 5 (Context, Prompt, and Attention Budget) and Principle 6 (Tools as Typed, Injectable Contracts). Violates zero principles.
  - *Verification:* Review `AGENTS.md` and `skills/task_planner/SKILL.md` against `TaskPlannerAgent.SYSTEM_PROMPT` and `evals/datasets/task_planner_flows.yaml`.

---

## 3. Scenario Updates

None. All seven scenarios in `evals/datasets/task_planner_flows.yaml` match the expected agent behavior and require zero edits.
