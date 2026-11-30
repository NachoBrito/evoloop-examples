# task-planner-python

Evaluation-ready **Task Planner** agent application created with `evoloop-new`.

- **Stack:** `python` (`uv`)
- **Framework:** `deepagents`
- **Domain:** `task_planner`
- **Domain Tools:** `list_tasks()`, `create_task(description: string, priority: string, due_date: dateTime)`

---

## Generated Artifacts

| Path | Purpose |
| :--- | :--- |
| `pyproject.toml` | `uv` manifest, Command-Line Interface (CLI) entrypoint, `[dependency-groups].eval`, and `pytest` config |
| `src/task_planner_python/client.py` | `@runtime_checkable` `TaskPlannerClient` `Protocol`, `Task` dataclass, and in-memory `DefaultTaskPlannerClient` |
| `src/task_planner_python/agent.py` | Checkpointer-backed `deepagents` agent factory, typed tool bindings, and compact `SYSTEM_PROMPT` |
| `src/task_planner_python/cli.py` | Runnable CLI application (`--prompt` single-shot or interactive Read-Eval-Print Loop (REPL)) |
| `AGENTS.md` and `skills/task_planner/SKILL.md` | Eagerly loaded rules and progressive-disclosure domain skill |
| `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Default engineering process constitution (review and adapt), prompt budgets, protected paths, and stack configuration |
| `evals/harness.py` and `evals/fakes.py` | Wired evaluation harness and deterministic `FakeTaskPlannerClient` with fault injection |
| `evals/deepagents_adapter.py` | Built-in `DeepAgentsAdapter` for LangGraph and `deepagents` |
| `evals/evaluators/` | Deterministic evaluators (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`) and LLM judge |
| `evals/datasets/task_planner_flows.yaml` | Starter single-turn YAML evaluation scenarios for `list_tasks` and `create_task` |
| `tests/test_eval_framework.py` and `tests/test_agentic_flows.py` | Fast offline unit tests and live evaluation test runner |
| `evaluations/README.md` | Chronological index of evaluation runs |

### Built-In Testability Principles

1. **External client interface:** Production clients and deterministic fakes share one `TaskPlannerClient` `Protocol`. Evaluations never depend on live external APIs.
2. **Default checkpointer and conversation memory:** The agent enables multi-turn `thread_id` state by default.
3. **Compact `SYSTEM_PROMPT` (`<= 120` words):** The offline unit test suite verifies the word count automatically.
4. **Eager and progressive memory:** `AGENTS.md` stores eager rules and `skills/task_planner/SKILL.md` stores behavioral rules and progressive workflows.

---

## Prerequisites and Setup

1. Install project dependencies:
   ```bash
   uv sync --group eval
   ```
2. Configure an OpenAI-compatible Large Language Model (LLM) endpoint (for example, local `llama-server --port 8080 --jinja`, Ollama, or a remote API):
   ```bash
   export LLM_BASE_URL="http://localhost:8080/v1"
   export LLM_MODEL="local-model"
   export LLM_API_KEY="not-needed"

   # Optional: separate stronger model for LLM-as-a-Judge evaluations
   # export EVAL_JUDGE_BASE_URL="https://..."
   # export EVAL_JUDGE_MODEL="..."
   # export EVAL_JUDGE_API_KEY="..."
   ```

---

## Run the Application

```bash
# Interactive chat REPL:
uv run task-planner-python

# Single-shot prompt:
uv run task-planner-python --prompt "Show my current tasks."
```

---

## Run Tests and Evaluations

### 1. Run the Offline Test Gate (No LLM Required)

```bash
uv run pytest
```

### 2. Validate and Expand the Scenario Dataset

Run `evoloop-scenarios` to validate or expand `evals/datasets/task_planner_flows.yaml`.

### 3. Run Live Agentic Flow Evaluations

```bash
# Deterministic evaluators only:
uv run pytest tests/test_agentic_flows.py --run-live-agent

# Deterministic evaluators and LLM-as-a-Judge:
uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge
```

---

## Next Steps with Evoloop

1. **Review and adapt the constitution (`evoloop-constitution`):** Review `.evoloop/memory/constitution.md` and adapt process rules, prompt word budget, and approval gates in `.evoloop/config.yaml`.
2. **Implement production calls:** Replace the in-memory store in `src/task_planner_python/client.py` with real backend calls. Update fixtures in `evals/fakes.py` as needed.
3. **Define agent behavior in scenarios (`evoloop-scenarios`):** Expand `evals/datasets/task_planner_flows.yaml` to cover multi-turn flows, error recovery, edge cases, and scope adherence. Keep `AGENTS.md` and `skills/task_planner/SKILL.md` aligned.
4. **Run the baseline evaluation (`evoloop-evaluate`):** Save raw output to `evaluations/<ts>/report`. Generate schema-validated `parsed.json`, `analysis.md`, and `tasks.md`.
5. **Iterate safely (`evoloop-implement` or `evoloop-evolve`):** Fix failures with traceable commits (`Eval:` trailers) and circuit breakers.
