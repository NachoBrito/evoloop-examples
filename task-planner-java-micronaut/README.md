# task-planner-java-micronaut

Evaluation-ready **Task Planner** agent application created with `evoloop-new`.

- **Stack:** `java` (`maven`)
- **Framework:** `micronaut` (Micronaut 5 on JDK 25)
- **Domain:** `task_planner`
- **Domain Tools:**
  - `list_tasks()`
  - `create_task(description: String, priority: String, due_date: LocalDateTime)`

---

## Generated Artifacts

| Path | Purpose |
| :--- | :--- |
| `pom.xml` | `maven` build manifest for Micronaut 5, LangChain4j, JUnit 5, and SnakeYAML |
| `src/main/java/com/example/taskplanner/Application.java` | Runnable Micronaut application entrypoint |
| `src/main/java/com/example/taskplanner/TaskItem.java` | Immutable task record and input validation helpers (`LOW`, `MEDIUM`, `HIGH`) |
| `src/main/java/com/example/taskplanner/TaskPlannerClient.java` and `DefaultTaskPlannerClient.java` | External client interface and runnable in-memory stub |
| `src/main/java/com/example/taskplanner/TaskPlannerTools.java` | `@Singleton` Micronaut Model Context Protocol (MCP) (`/mcp`) and LangChain4j `@Tool` bean backed by `TaskPlannerClient` |
| `src/main/java/com/example/taskplanner/TaskPlannerFactory.java` | Micronaut `@Factory` for client, memory, and LangChain4j `AiServices` agent beans |
| `src/main/java/com/example/taskplanner/TaskPlannerController.java` | Micronaut HTTP controller (`GET /api/task_planner/health` and `POST /api/task_planner/chat`) |
| `src/main/resources/application.yml` | Micronaut server, MCP HTTP server (`/mcp`), and Large Language Model (LLM) endpoint configuration |
| `src/main/java/com/example/taskplanner/ConversationMemory.java` and `TurnOutcome.java` | Default thread-scoped checkpointer and structured turn result |
| `src/main/java/com/example/taskplanner/TaskPlannerAgent.java` | Checkpointer-backed Micronaut agent with compact `SYSTEM_PROMPT`, tool dispatch, and `runTurn()` |
| `AGENTS.md` and `skills/task_planner/SKILL.md` | Eagerly loaded rules and progressive-disclosure domain skill |
| `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Default engineering process constitution, prompt budgets, protected paths, and stack configuration |
| `src/test/java/com/example/taskplanner/evals/` | `FakeTaskPlannerClient`, `AgentAdapter`, `DeterministicEvaluators`, `LlmJudgeEvaluators`, offline `EvalFrameworkTest`, and live `AgenticFlowEvalTest` |
| `evals/datasets/task_planner_flows.yaml` | Starter single-turn and multi-turn YAML evaluation scenarios |
| `evaluations/README.md` | Chronological index of evaluation runs |

### Built-In Testability Principles

1. **External client interface:** Production clients and deterministic fakes share one Java interface (`TaskPlannerClient`). Evaluations never depend on live external services.
2. **Default checkpointer and conversation memory:** The agent enables multi-turn `thread_id` state by default.
3. **Compact `SYSTEM_PROMPT` (`<= 120` words):** The offline unit test suite verifies the word count automatically.
4. **Eager and progressive memory:** `AGENTS.md` stores eager rules and `skills/task_planner/SKILL.md` stores behavioral rules and workflows.

---

## Prerequisites and Setup

1. Compile the project and download dependencies:
   ```bash
   mvn test-compile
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

1. Start the Micronaut HTTP and MCP server. It defaults to port `9000` (`SERVER_PORT`) to avoid port `8080` conflicts with `llama-server`:
```bash
mvn mn:run
```

2. Send a chat request. The server also exposes MCP tools at `http://localhost:9000/mcp`:
```bash
curl -s -X POST http://localhost:9000/api/task_planner/chat \
  -H "Content-Type: application/json" \
  -d '{"threadId":"demo-1","message":"Create a HIGH priority task to Prepare sprint demo due 2026-12-10T15:00:00."}'
```

---

## Run Tests and Evaluations

### 1. Run the Offline Test Gate (No LLM Required)

```bash
mvn test
```

### 2. Validate and Expand the Scenario Dataset

Ask your coding agent to run `evoloop-scenarios` to validate or expand `evals/datasets/task_planner_flows.yaml`.

### 3. Run Live Agentic Flow Evaluations

```bash
# Deterministic evaluators only:
mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true

# Deterministic evaluators and LLM-as-a-Judge:
mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true
```

---

## Next Steps with Evoloop

1. **Review and adapt the constitution (`evoloop-constitution`):** Review `.evoloop/memory/constitution.md` and adapt process principles, prompt word budgets, and approval gates in `.evoloop/config.yaml`.
2. **Implement production persistence:** Replace the in-memory list in `src/main/java/com/example/taskplanner/DefaultTaskPlannerClient.java` with a database or external task API.
3. **Expand agent behavior scenarios (`evoloop-scenarios`):** Add cases in `evals/datasets/task_planner_flows.yaml` for additional edge cases and multi-turn flows. Keep `AGENTS.md` and `skills/task_planner/SKILL.md` aligned.
4. **Run the baseline evaluation (`evoloop-evaluate`):** Save raw output to `evaluations/<ts>/report` and generate schema-validated `parsed.json`, `analysis.md`, and `tasks.md`.
5. **Iterate safely (`evoloop-implement` or `evoloop-evolve`):** Fix failures with traceable commits (`Eval:` trailers) and circuit breakers.
