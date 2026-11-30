# __PROJECT_NAME__ Constitution

> Unbreakable engineering process rules for agentic flow development, evaluation-driven delivery, and automated evolution.
> Define expected agent behavior in scenario datasets (`evals/datasets/`) and implement it in `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/`.
> This constitution governs only how developers and coding agents design, evaluate, modify, and commit this codebase.
> `evoloop-new` generated this default engineering process definition. Review and adapt it to your team needs with `evoloop-constitution`.

---

## Core Principles

### 1. Evals Before Features and Anti-Reward-Hacking
- **Rationale**: Unverified prompts regress silently, and weakened tests hide real agent defects. Eval-first delivery and mechanical path guards keep every pass rate trustworthy.
- **Rule**:
  - Ship every prompt, tool, or agent flow with an evaluation scenario that fails before the change and passes after it.
  - Add a regression scenario to the evaluation set for every resolved behavioral bug.
  - Keep `governance.protected_paths` (`.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, and live evaluation runners) immutable during automated evolution.
  - Never edit `protected_paths` or `governance.evaluator_paths` without raw `evaluations/<timestamp>/report` evidence, an exact proposed diff, and explicit human approval.
  - Add an offline regression test before any evaluator fix, and never weaken assertions.
- **How To Apply**:
  - *Violation*: Shipping a new tool without a scenario, or removing a failing `forbidden_substrings` check to raise pass rates.
  - *Compliant*: Adding a failing scenario first, or halting automated evolution with raw `report` evidence to request human approval.

### 2. Strict Scope Discipline and Ambiguity Halts Execution
- **Rationale**: Unrequested edits break passing evaluations, and unconfirmed assumptions solve the wrong problem. Small, clarified diffs keep automated loops predictable and traceable.
- **Rule**:
  - Implement only what the user request or active task in `evaluations/<timestamp>/tasks.md` requires.
  - Trace every changed line in a diff to an explicit task or failing evaluation check.
  - Never guess missing scenario expectations, tool contracts, error policies, or approval boundaries.
  - If multiple valid interpretations exist, stop before you edit code or scenarios.
  - Ask at most three clarifying questions and wait for explicit user confirmation.
- **How To Apply**:
  - *Violation*: Refactoring unrelated helpers or inventing a silent default value for an unsupported input without user confirmation.
  - *Compliant*: Editing only files required by the active task and asking the user before authoring unconfirmed behavior.

### 3. Authority Proportional to Blast Radius and Eval Coverage
- **Rationale**: Over-privileged tools turn model errors into irreversible damage. Scaling tool permissions with verified evaluation coverage contains runtime blast radius.
- **Rule**:
  - Grant tool permissions based on verified evaluation coverage, never based on demo convenience.
  - Never grant write or mutating access to an external system without a deterministic fake or sandbox for testing.
  - Gate every destructive tool (delete, send, pay, deploy) behind revertibility, human confirmation, or a pre-approval token.
- **How To Apply**:
  - *Violation*: Exposing an ungated live refund or delete tool before adding deterministic fakes and safety scenarios.
  - *Compliant*: Starting with read-only tools, injecting fakes for mutating tools, and gating destructive actions behind explicit human confirmation.

### 4. Deterministic First, Probabilistic Where Necessary
- **Rationale**: Prompts are slow and fragile for deterministic logic, while brittle string lists break on valid conversational phrasing. Splitting deterministic and probabilistic work sharpens both runtime behavior and evaluation signals.
- **Rule**:
  - Implement parsing, validation, formatting, retrieval, and structured routing in deterministic code.
  - Reserve the Large Language Model (LLM) for irreducibly probabilistic steps such as generation, open-ended intent handling, and semantic judgment.
  - Use deterministic evaluators for objective facts, tool policy, efficiency budgets, and `forbidden_substrings`.
  - Never place conversational synonym lists in `grounded_any_of`.
  - Use an independent, stronger `EVAL_JUDGE_MODEL` to grade tone, clarity, and open-ended phrasing with full multi-turn context.
- **How To Apply**:
  - *Violation*: Parsing structured tool arguments with an LLM prompt, or placing `["sorry", "apologize", "unable"]` in `grounded_any_of`.
  - *Compliant*: Parsing structured inputs in deterministic code, blocking fabricated values with `forbidden_substrings`, and grading apology tone with `rubric_criteria`.

### 5. Context, Prompt, and Attention Budget
- **Rationale**: Tokens in context cost money and compete for finite model attention. Unbounded prompt patches cause instruction drift, rule conflicts, and regression loops.
- **Rule**:
  - Keep `SYSTEM_PROMPT` within `budgets.max_system_prompt_words` (`<= __MAX_SYSTEM_PROMPT_WORDS__` words, target 60 to 100 words).
  - Justify every token across `SYSTEM_PROMPT`, tool schemas, `AGENTS.md`, `skills/__DOMAIN__/SKILL.md`, and injected memory.
  - Preserve cache-friendly context ordering with a stable prefix (system instructions and tool schemas) and a volatile suffix (turn history and retrieved context).
  - Consolidate existing rules when you fix a failure, and never append duplicate `NEVER` patches.
  - Delete any prompt instruction or example that does not change an observed evaluation behavior.
  - Check `skill_loaded` before you rely on `SKILL.md`-only edits.
  - Pair every inclusion rule with an anti-hallucination guardrail, and write one concrete action per edge case.
- **How To Apply**:
  - *Violation*: Appending a third `NEVER` sentence to `SYSTEM_PROMPT` or keeping unused examples that affect zero evaluations.
  - *Compliant*: Merging the constraint into one concise rule, keeping dynamic state in the suffix, and pruning ineffective prompt lines.

### 6. Tools as Typed, Injectable Contracts
- **Rationale**: Ambiguous tool interfaces and ambient network clients break both model reliability and deterministic evaluations. Typed contracts and explicit injection make tool calls predictable and testable.
- **Rule**:
  - Define every tool with a JavaScript Object Notation (JSON) or typed schema, a side-effect profile, and an error taxonomy.
  - Author tool descriptions with the same rigor as `SYSTEM_PROMPT`, because the model reads them as prompt instructions.
  - Place every external backend behind an explicit interface (`Protocol` in Python or interface in Java).
  - Pass clients explicitly to the agent factory, with zero ambient singletons or import-time network side effects.
  - Enable multi-turn conversation state (checkpointer or conversation memory) by default so multi-turn evaluations run reliably.
- **How To Apply**:
  - *Violation*: Instantiating a live HTTP client inside a tool function with an undocumented error shape and vague description.
  - *Compliant*: Injecting a client interface into the agent factory, enumerating tool error codes, and writing a precise tool description.

### 7. Transparent, Deletable Agent Flows
- **Rationale**: Deep framework wrappers obscure the actual prompt sent to the model and slow down iteration. Small, transparent components make agent flows easy to inspect, replace, and evolve.
- **Rule**:
  - Keep prompts, tools, and orchestration flows small enough that one engineer can delete and rewrite them cleanly.
  - Reject opaque framework abstractions that hide prompts, tool schemas, or message assembly from the developer.
  - Keep prompts and glue logic inline until two concrete flows require the exact same wording or helper.
- **How To Apply**:
  - *Violation*: Building a generic multi-layer prompt-factory hierarchy for a single agent flow.
  - *Compliant*: Keeping one readable, version-controlled prompt and thin tool wiring that any engineer can inspect directly.

### 8. Per-Turn Observability and Replayable Traces
- **Rationale**: Session-level summaries hide which turn, tool error, or prompt change caused a failure. Structured per-turn traces make agent defects diagnosable and replayable without guesswork.
- **Rule**:
  - Record per-turn telemetry for every model call: model ID, prompt version, tool calls, errors, tokens, latency, `skill_loaded`, and scenario ID.
  - Emit structured diagnostic fields instead of unstructured print lines in runtime and harness code.
  - Preserve enough turn-level trace data in `evaluations/<timestamp>/report` to inspect and replay any failing turn against local fixtures.
- **How To Apply**:
  - *Violation*: Logging only the final session answer as plain text with no tool-call trace or model identifier.
  - *Compliant*: Recording structured per-turn tool calls, errors, latency, `skill_loaded`, and model metadata in every evaluation trace.

### 9. Pinned Models, Fast Offline Gates, and Discoverable Commands
- **Rationale**: Silent upstream model updates invalidate benchmarks, and slow or undocumented test setups block daily iteration. Pinned models and fast uniform commands keep local runs identical to Continuous Integration (CI).
- **Rule**:
  - Pin exact model versions for the target agent and `EVAL_JUDGE_MODEL` to prevent silent evaluation drift.
  - Store all repeatable build, offline test, and live evaluation commands in `.evoloop/config.yaml` with no undocumented local flags.
  - Run `__OFFLINE_TEST_CMD__` against local fixtures (`<= 30` seconds target, 100% pass) before every commit and live evaluation.
  - Add a failing offline regression test for every code or evaluator bug fix, and test `budgets.max_system_prompt_words` automatically.
- **How To Apply**:
  - *Violation*: Pointing evaluations at an unpinned floating model alias or fixing a harness parser bug without an offline regression test.
  - *Compliant*: Pinning exact model IDs, adding a failing offline test first, and running `__OFFLINE_TEST_CMD__` to 100% pass.

### 10. Traceable Atomic Commits and Fast Rollback
- **Rationale**: Mixed commits hide which change moved a benchmark and make broken prompt updates hard to revert. Separate atomic commits let teams roll back bad prompt or code changes cleanly in one step.
- **Rule**:
  - Commit each task section (`Code Fixes`, `Skill and Agent Memory Updates`, and `Scenario Updates`) in a separate atomic commit.
  - Attach the Git trailer `Eval: evaluations/<timestamp>/analysis.md` to every evaluation-driven commit.
  - Keep prompt and skill edits separate from runtime refactors so a regressed prompt rolls back in one commit.
- **How To Apply**:
  - *Violation*: Mixing runtime code edits, `SKILL.md` changes, and dataset updates into one commit with no `Eval:` trailer.
  - *Compliant*: Committing Section 1 and Section 2 separately through `evoloop-implement` with `Eval: evaluations/<timestamp>/analysis.md`.

---

## Operational Guardrails

### Anti-Gold-Plating Mandate
Coding agents must never use engineering principles as an excuse to build unrequested abstractions or speculative infrastructure.
- Principles 4 through 10 govern how to implement requested work. They never authorize building unrequested work.
- Minimal in-place logic beats generic infrastructure.

### Escalation Protocol
If a fix requires new dependencies, architectural changes, destructive tool permissions, or edits to `governance.protected_paths` or `governance.evaluator_paths`:
1. Halt implementation immediately.
2. Present objective evidence from `evaluations/<timestamp>/report` and the exact proposed diff.
3. Wait for explicit human approval before you proceed.

### Technical Writing Standard
Follow `.agents/skills/evoloop-constitution/references/writing-guide.md` for all human-targeted documents, YAML comments, docstrings, Javadocs, and code comments:
- Use active voice, simple tenses, short sentences (20 words or fewer for procedures and 25 words or fewer for descriptions), and consistent terminology.
- Avoid Latin abbreviations, slashes for `and` or `or`, semicolons joining clauses, and parenthetical side thoughts.

---

## Verification, Quality Gates, and Review Standards

### Decision-Ready Diff Audit Gate
Every change must pass these objective checks before acceptance:
1. **Eval-First Integrity**: New behavior has a failing-then-passing scenario, protected-path guards pass, and protected or evaluator edits have human approval. (Principle 1)
2. **Scope and Ambiguity**: Every modified line maps to an explicit request or active task, with zero unconfirmed assumptions or silent fallbacks. (Principle 2)
3. **Blast Radius**: Write tools have deterministic fakes, and destructive tools are revertible or human-gated. (Principle 3)
4. **Deterministic Split**: Deterministic logic stays in code, deterministic evaluators check objective tokens only, and semantic prose uses an independent judge. (Principle 4)
5. **Context and Attention**: `SYSTEM_PROMPT` stays within `max_system_prompt_words`, prefix ordering is cache-friendly, rules are consolidated, and `skill_loaded` was checked. (Principle 5)
6. **Tool Contracts**: Tools expose typed schemas, error taxonomies, and prompt-grade descriptions behind injectable interfaces with default conversation state. (Principle 6)
7. **Flow Transparency**: Prompts and orchestration stay visible, small, and replaceable with zero opaque wrappers. (Principle 7)
8. **Per-Turn Observability**: Model calls emit structured per-turn telemetry sufficient for offline inspection and replay. (Principle 8)
9. **Offline Gate and Pinning**: Model versions are pinned, commands live in `.evoloop/config.yaml`, `__OFFLINE_TEST_CMD__` passes 100%, and every bug fix adds an offline regression test. (Principle 9)
10. **Commit Traceability**: Each task section has an atomic commit with an `Eval:` Git trailer that rolls back cleanly. (Principle 10)
11. **Technical Writing**: All added or edited documentation and comments follow `writing-guide.md`. (Technical Writing Standard)

---

## Governance

### Precedence Hierarchy
Governance in `__PROJECT_NAME__` follows a strict priority order:
1. **Priority 1 (Absolute Precedence)**:
   - **Principle 1 (Evals Before Features and Anti-Reward-Hacking)**
   - **Principle 2 (Strict Scope Discipline and Ambiguity Halts Execution)**
   - **Principle 3 (Authority Proportional to Blast Radius and Eval Coverage)**
2. **Priority 2 (Engineering and Quality Standards)**:
   - Principles 4 through 10, operational guardrails, and quality gates.

*Conflict Rule*: If a Priority 2 principle conflicts with Priority 1 (for example, enforcing a guardrail requires editing unrelated files, weakening an evaluation, or expanding blast radius), Priority 1 prevails. Halt and follow the Escalation Protocol.

### Amendment Procedure
Amendments to this constitution must stay deliberate and documented:
1. Provide a clear rationale and impact summary for every added, changed, or removed principle.
2. Obtain explicit review and approval from the project owner.
3. Update `.evoloop/config.yaml` and affected templates if an amendment changes budgets, commands, or protected paths.

### Versioning Policy
This constitution uses semantic versioning (`MAJOR.MINOR.PATCH`):
- **MAJOR**: Backward-incompatible governance changes, removed principles, or relaxed scope, blast-radius, or anti-reward-hacking controls.
- **MINOR**: Added principles, new quality gates, or expanded operational guardrails.
- **PATCH**: Non-semantic clarifications, wording refinements, or formatting fixes.

### Compliance Review Expectations
Compliance with this constitution is mandatory across every Evoloop workflow:
- `evoloop-scenarios`, `evoloop-evaluate`, `evoloop-implement`, and `evoloop-evolve` must load and enforce `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`.
- Every task in `evaluations/<timestamp>/tasks.md` must cite applicable principles by number and name and confirm zero violations.
- Reviewers and coding agents must cite specific principles by number and name when they flag violations.

**Version**: 1.0.0 | **Ratified**: __DATE__ | **Last Amended**: __DATE__
