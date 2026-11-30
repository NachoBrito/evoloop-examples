# Evoloop Examples

Illustrative examples of AI agents built and refined with **[Evoloop](https://github.com/NachoBrito/evoloop)**, an evaluation-driven development framework for agentic flows.

This repository includes examples across different languages, frameworks, and stacks, and will continue to grow with additional agents over time.

---

## About Evoloop

**[Evoloop](https://github.com/NachoBrito/evoloop)** is a cross-agent skill bundle (`.agents/skills/`) and CLI (`evoloop-cli`) that brings structured, evaluation-driven development to agentic applications—both for new projects (**greenfield** via `evoloop-new`) and existing codebases (**brownfield** via `evoloop-init`).

Key ideas behind the framework:

- **Process governance (`.evoloop/`):** Separates engineering process rules (`.evoloop/memory/constitution.md` and `.evoloop/config.yaml`—covering scope discipline, prompt word budgets, protected paths, and approval gates) from agent runtime behavior (`SYSTEM_PROMPT`, `AGENTS.md`, and `skills/`).
- **Behavior as YAML scenarios (`evals/datasets/`):** Defines expected single-turn and multi-turn behavior using deterministic checks (tool trajectories, tool policies, call budgets, groundedness, and anti-hallucination rules) alongside LLM-as-a-Judge rubrics.
- **Repeatable self-healing loop:** Cycles through `evoloop-evaluate`, `evoloop-implement`, and `evoloop-evolve` to run evaluations, archive versioned reports (`report`, `parsed.json`, `analysis.md`, `progress.md`, `tasks.md`), apply atomic commits with `Eval:` Git trailers, and enforce circuit breakers plus human approval gates to prevent regressions and reward hacking.
- **Multi-language architecture:** Pairs language-native test runners with a stack-agnostic `parsed.json` (v1.0) reporting contract. Built-in support covers **Python** (`uv` + `pytest`: `deepagents`, `custom`) and **Java** (Maven/Gradle + JUnit 5: `custom`, `micronaut`, `spring-ai`, `langchain4j`), with extensibility to other stacks.

See the [Evoloop repository](https://github.com/NachoBrito/evoloop) for installation instructions, guides, and full documentation.

---

## Examples

| Example | Stack / Framework | Description | Evaluations |
| :--- | :--- | :--- | :--- |
| [`task-planner-python`](./task-planner-python/README.md) | Python (`uv`, `deepagents`) | Task Planner agent with `list_tasks` and `create_task` tools, deterministic fakes, and multi-turn memory. | [3 runs: 60% → 100%](./task-planner-python/evaluations/README.md) |
| [`task-planner-java-micronaut`](./task-planner-java-micronaut/README.md) | Java (Maven, Micronaut 5, LangChain4j) | Task Planner HTTP & MCP agent with `list_tasks` and `create_task` tools, deterministic fakes, and multi-turn memory. | [4 runs: 57% → 100%](./task-planner-java-micronaut/evaluations/README.md) |

*More examples built with additional languages and agent frameworks will be added here over time.*

---

## Running an Example

Each subdirectory is a self-contained project with its own `README.md` detailing prerequisites, LLM endpoint configuration, offline unit tests, and live evaluation commands.
