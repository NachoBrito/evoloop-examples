# __PROJECT_NAME__

Evaluation-ready **__DOMAIN_TITLE__** agent application created with `evoloop-new`.

- **Stack:** `__STACK__` (`__BUILD_TOOL__`)
- **Framework:** `__FRAMEWORK__`
- **Domain:** `__DOMAIN__`
- **Domain Tools:** __TOOLS_INLINE__

---

## Generated Artifacts

__PROJECT_LAYOUT_MD__

### Built-In Testability Principles

1. **External client interface:** Production clients and deterministic fakes share one interface (`Protocol` or Java interface). Evaluations never depend on live external APIs.
2. **Default checkpointer and conversation memory:** The agent enables multi-turn `thread_id` state by default.
3. **Compact `SYSTEM_PROMPT` (`<= __MAX_SYSTEM_PROMPT_WORDS__` words):** The offline unit test suite verifies the word count automatically.
4. **Eager and progressive memory:** `AGENTS.md` stores eager rules and `skills/__DOMAIN__/SKILL.md` stores behavioral rules and progressive workflows.

---

## Prerequisites and Setup

1. Install project dependencies:
   ```bash
   __SETUP_CMD__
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

__RUN_APP_SECTION_MD__

---

## Run Tests and Evaluations

### 1. Run the Offline Test Gate (No LLM Required)

```bash
__OFFLINE_TEST_CMD__
```

### 2. Validate and Expand the Scenario Dataset

Ask your coding agent to run `evoloop-scenarios` to validate or expand `evals/datasets/__DOMAIN___flows.yaml`.

### 3. Run Live Agentic Flow Evaluations

```bash
# Deterministic evaluators only:
__LIVE_EVAL_CMD__

# Deterministic evaluators and LLM-as-a-Judge:
__LIVE_EVAL_JUDGE_CMD__
```

---

## Next Steps with Evoloop

1. **Review and adapt the constitution (`evoloop-constitution`):** `evoloop-new` generated `.evoloop/memory/constitution.md` with a default engineering process definition. Review it and adapt its process principles, prompt word budget, and approval gates in `.evoloop/config.yaml` to match your team.
2. **Implement production calls:** Replace the stub logic in `__CLIENT_FILE__` with real backend calls. Add realistic deterministic fixtures in `__FAKES_FILE__`.
3. **Define agent behavior in scenarios (`evoloop-scenarios`):** Expand `evals/datasets/__DOMAIN___flows.yaml` to define happy path, input validation, multi-turn flows, error recovery, edge cases, and scope adherence. Keep `AGENTS.md` and `skills/__DOMAIN__/SKILL.md` aligned.
4. **Run the baseline evaluation (`evoloop-evaluate`):** Save raw output to `evaluations/<ts>/report`. Generate schema-validated `parsed.json`, `analysis.md`, and `tasks.md`.
5. **Iterate safely (`evoloop-implement` or `evoloop-evolve`):** Fix failures with traceable commits (`Eval:` trailers) and circuit breakers.
