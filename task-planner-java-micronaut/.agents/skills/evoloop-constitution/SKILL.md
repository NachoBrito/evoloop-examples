---
name: evoloop-constitution
description: Establish and adapt project-wide engineering process governance, architectural testability principles, prompt hygiene budgets, protected evaluation paths, and automated-evolution approval boundaries in `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`. Use before initializing an existing repository or to review and customize the default constitution scaffolded by `evoloop-new`.
---

# Evoloop Constitution

Establish or adapt the unbreakable engineering process rules for an agentic project across its lifecycle. This skill creates and maintains two durable, versioned governance artifacts:

- `.evoloop/memory/constitution.md` — human- and agent-readable **Core Engineering Principles**, **Operational Guardrails**, **Quality Gates**, and **Governance Rules** (precedence, amendments, versioning, and compliance).
- `.evoloop/config.yaml` — machine-readable paths, test commands, prompt budgets, protected and evaluator path lists, and circuit-breaker settings consumed by every `evoloop-*` script.

> **Strict Separation of Concerns:**
> - **`.evoloop/memory/constitution.md` is 100% about the engineering process** (eval-first delivery, scope discipline, blast-radius controls, deterministic boundaries, context budgets, typed tool contracts, transparent flows, per-turn observability, pinned offline gates, and traceable commits).
> - **Never document product-agent domain behavior in the constitution.** Define expected agent behavior in scenario definitions (`evals/datasets/*.yaml`) with `evoloop-scenarios`, and implement runtime rules in `SYSTEM_PROMPT`, `AGENTS.md`, and `skills/<domain>/SKILL.md`.
>
> **Role in Every Journey:**
> - **Greenfield (new repo):** `evoloop-new` scaffolds `.evoloop/memory/constitution.md` with a default engineering process definition. Review it with `evoloop-constitution` and adapt its principles, budgets, and approval gates to match your team.
> - **Brownfield (existing repo):** Run `evoloop-constitution` **first**, before `evoloop-init`, to establish your engineering governance, repository paths, and approval boundaries.
> - **Ongoing governance:** Re-run `evoloop-constitution` only when engineering standards, prompt budgets, test gates, or approval rules change — not when you add agent tools, skills, or domain scenarios.

## Why Process Governance Matters Downstream

Every downstream skill reads `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` first:
- **`evoloop-scenarios`:** Enforces the deterministic-against-semantic evaluation split (objective tokens in `grounded_any_of`, no brittle synonym lists) and `writing-guide.md` style rules.
- **`evoloop-evaluate`:** Grounds four-bucket root-cause triage (`analysis.md`) in process discipline and requires every item in `tasks.md` to cite the applicable constitutional principles and confirm zero violations.
- **`evoloop-implement`:** Enforces minimum viable diffs, `budgets.max_system_prompt_words`, consolidation over appends, offline regression tests, protected and evaluator path guards (`check_scope.py`), and atomic commits with `Eval:` Git trailers (`commit_section.py`).
- **`evoloop-evolve`:** Enforces `.evolve-lock` human-approval pauses and circuit breakers so automated loops improve real agent quality instead of weakening scenarios or evaluators.

## Writing Style Requirement

Before you write or edit any human-targeted document or code comment, read [`references/writing-guide.md`](./references/writing-guide.md). Apply its Simplified Technical English rules (active voice, simple tenses, imperative instructions, 20-word procedural and 25-word descriptive sentence limits, 3-word noun cluster limit, no Latin abbreviations, no slashes for `and` or `or`, no semicolons joining clauses, no parenthetical side thoughts, and properly placed `CAUTION` notices) to:
- `.evoloop/memory/constitution.md`
- Comments in `.evoloop/config.yaml`
- Any other generated or edited project documentation and code comments

## Workflow

### Step 1: Inspect the Target Project
Read existing project documentation and configuration to avoid asking redundant questions:
- Existing `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` (if present)
- `README.md`, build manifests (`pyproject.toml`, `pom.xml`, `build.gradle*`), and CI definitions
- Existing agent entry points (for example, `src/**/agent*.py` or `src/main/java/**/*Agent.java`)
- Existing `evals/`, `tests/`, or `evaluations/` directories (if present)

### Step 2: Gather Missing Engineering Governance Decisions
If any of the following cannot be inferred from the repository, ask the user at most three concise questions:
1. **Process Principles and Blast Radius:** Which engineering rules from the default template need adjustment or additions (for example, destructive-tool confirmation rules, static-analysis gates, or telemetry fields)?
2. **Context and Prompt Budget:** Target word ceiling for `SYSTEM_PROMPT` (default: `120` words) to protect model attention and prevent `NEVER`-clause growth.
3. **Approval Boundary in Evolve Mode:** Default pauses for human approval on **both** `protected_paths` (`.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `evals/datasets/**`, live eval tests) and `evaluator_paths` (`evals/evaluators/**`). Confirm whether to keep this default.
4. **Pinned Models and Judge Independence:** Recommend pinning explicit model versions for both the target agent and a separate, stronger `EVAL_JUDGE_MODEL` (via environment variable) to prevent silent drift.

*(Do not ask for product-agent domain rules here. Direct domain capabilities and tool policies to `skills/<domain>/SKILL.md`, `AGENTS.md`, and `evals/datasets/*.yaml` via `evoloop-scenarios`.)*

### Step 3: Write or Update `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`
Use `templates/constitution.md` and `templates/config.yaml` as the structural baseline:
- Replace all `<placeholder>` tokens (`<PROJECT_NAME>`, `<MAX_SYSTEM_PROMPT_WORDS>`, `<OFFLINE_TEST_CMD>`, `<DATE>`) with concrete project values.
- Keep `.evoloop/memory/constitution.md` 100% focused on the engineering process. Remove any product-agent behavioral rules if migrating an older constitution.
- Ensure every path in `.evoloop/config.yaml` (`constitution`, `dataset`, `system_prompt_file`, `mutable_paths`, `protected_paths`, `evaluator_paths`) matches the repository layout.
- Keep `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` inside `governance.protected_paths`.
- Bump the semantic version (`MAJOR.MINOR.PATCH`) and `Last Amended` date when amending an existing constitution.

### Step 4: Verify
- Confirm `.evoloop/memory/constitution.md` has zero unresolved placeholders, contains zero product-agent domain rules, and follows `references/writing-guide.md`.
- Confirm `.evoloop/config.yaml` parses cleanly as valid YAML and its comments follow `references/writing-guide.md`.
- Summarize the ratified principles, prompt budget, and protected paths for the user, and point to the next step (`evoloop-init` for brownfield repositories without an eval harness, or `evoloop-scenarios` to define agent behavior in scenario datasets).
