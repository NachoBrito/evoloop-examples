---
name: evoloop-init
description: Adopt evoloop in an existing agent repository (brownfield) without overwriting runtime code. Inspects the repository, persists the detected/selected stack (`python` or `java`) in `.evoloop/config.yaml`, and scaffolds only the native evaluation harness, adapter stubs, starter dataset, and `evaluations/README.md`. Use `evoloop-new` instead when starting from an empty folder.
---

# Evoloop Init (Existing Agent / Brownfield)

Add a native `evoloop` evaluation harness to an **existing** agent repository without touching or overwriting existing runtime source files (`src/**`, `AGENTS.md`, `skills/**`).

> **Starting from an empty folder?** Use **`evoloop-new`** instead — it interactively scaffolds a complete, runnable, evaluation-ready agent project from scratch (runtime code, client interface, checkpointer, `AGENTS.md`, `SKILL.md`, `.evoloop/`, and wired evaluation harness).

Supported built-in stacks:
- **`python`** (`uv` + `pytest`, `AgentAdapter` with built-in `DeepAgentsAdapter`, `agentevals` + `arize-phoenix-evals`, `report_format: pytest`)
- **`java`** (`maven` or `gradle` + JUnit 5, `AgentAdapter`, native `DeterministicEvaluators`, `AgenticFlowEvalTest`, `report_format: junit-xml`)

## Non-Destructive Brownfield Guarantee

`evoloop-init` **never creates or modifies** existing agent implementation files (`src/<pkg>/**`, `src/main/**`, `AGENTS.md`, `skills/**`). It only:
1. Inspects the repository (read-only) to detect stack, build tool, framework, package, and prompt file.
2. Creates evaluation harness files (`evals/`, eval tests, `evaluations/README.md`) — skipping any file that already exists unless `--force` is passed.
3. Appends `[dependency-groups].eval` and `[tool.pytest.ini_options]` to `pyproject.toml` (Python) if missing, without altering existing `[project]` dependencies.
4. Persists `project.stack`, `project.build_tool`, `project.report_format`, `paths`, `commands`, and `governance` into `.evoloop/config.yaml`.

## Writing Style Requirement

Before writing or customizing any human-targeted document or code comment, read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`). Apply its Simplified Technical English rules to every generated or edited:
- Documentation file (`evaluations/README.md`, `.evoloop/config.yaml` comments, scenario YAML comments)
- Code comment, Python docstring, and Java Javadoc added while wiring `TODO(domain)` spots in `evals/`, `tests/`, or `src/test/java/**/evals/`

## Workflow

### Step 1: Inspect the Existing Repository (Read-Only)
Run the repository detector first:
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py --target . --detect
```

- If `has_manifest` is `false` and `is_empty_project` is `true`, **stop and recommend `evoloop-new`** for greenfield project creation.
- Review `.evoloop/config.yaml` (if `evoloop-constitution` was already run). If `.evoloop/memory/constitution.md` does not exist yet, recommend running `evoloop-constitution` before or right after initialization.

### Step 2: Confirm Detected Stack & Domain
Confirm the detected settings with the user (or ask only for missing fields):
- **Stack:** `python` or `java`
- **Build tool:** `uv` (Python) or `maven` / `gradle` (Java)
- **Framework:** `deepagents` or `custom` (Python); `custom`, `spring-ai`, `langchain4j`, or `micronaut` (Java)
- **Java base package** (if `java`, e.g., `com.example.agent`)
- **Domain name** (short `snake_case`, e.g., `billing`, `support`)

### Step 3: Run the Brownfield Scaffolder
Run `scaffold_evals.py` (use `--dry-run` first to preview changes):

**Auto-detected stack (recommended for existing repos):**
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --domain <domain_name>
```

**Explicit Python (`uv` + `pytest`):**
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --stack python \
  --domain <domain_name> \
  --framework deepagents
```

**Explicit Java (`maven` or `gradle` + JUnit 5):**
```bash
uv run .agents/skills/evoloop-init/scripts/scaffold_evals.py \
  --target . \
  --stack java \
  --build-tool maven \
  --java-package com.example.agent \
  --domain <domain_name>
```

### Step 4: Wire Domain Adapters (Without Rewriting Runtime Architecture)
Customize only the clearly marked `TODO(domain)` spots:
- **Python:**
  - `evals/fakes.py` — Deterministic fake client implementing your existing client interface/protocol with `fail_mode="service_outage"`.
  - `evals/harness.py` — Set `DOMAIN_TOOLS`, wire `build_fake_client()` and `create_agent_for_eval()` (injecting your fake client and a checkpointer/state store for multi-turn state).
  - `evals/evaluators/deterministic.py` — Optional `TOOL_ARG_MATCHERS` / `TOOL_ARG_NORMALIZERS`.
  - `evals/evaluators/llm_judge.py` — Domain judge persona guidelines.
- **Java:**
  - Ensure `org.junit.jupiter:junit-jupiter` and `org.yaml:snakeyaml` are in test dependencies (`pom.xml` / `build.gradle`).
  - Wire `DOMAIN_TOOLS` and `createAdapter()` in `AgenticFlowEvalTest.java`.

### Step 5: Verify Offline Gate
Run the configured offline test command from `.evoloop/config.yaml`:
- **Python:** `uv sync --group eval && uv run pytest`
- **Java (Maven):** `mvn test`
- **Java (Gradle):** `./gradlew test`

All offline unit tests MUST pass before proceeding to `evoloop-scenarios` or `evoloop-evaluate`.
