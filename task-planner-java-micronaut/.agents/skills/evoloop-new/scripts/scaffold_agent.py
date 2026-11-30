#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Greenfield scaffolder: create a minimal runnable, evaluation-ready agent application from scratch."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
INIT_SCRIPT_PATH = (
    Path(__file__).resolve().parents[2] / "evoloop-init" / "scripts" / "scaffold_evals.py"
)

IGNORED_EMPTY_DIR_ENTRIES = frozenset({".git", ".agents", ".DS_Store"})
IGNORED_TEMPLATE_SUFFIXES = frozenset({".iml", ".pyc"})
IGNORED_TEMPLATE_NAMES = frozenset({".DS_Store"})


def _is_ignored_template(path: Path) -> bool:
    return (
        path.is_dir()
        or path.name in IGNORED_TEMPLATE_NAMES
        or path.suffix in IGNORED_TEMPLATE_SUFFIXES
        or "__pycache__" in path.parts
    )

AGENT_STACK_DEFAULTS: dict[str, dict[str, Any]] = {
    "python": {
        "build_tool": "uv",
        "build_tools": ("uv",),
        "framework": "deepagents",
        "frameworks": ("deepagents", "custom"),
        "offline_test_cmd": {"uv": "uv run pytest"},
        "live_eval_cmd": {"uv": "uv run pytest tests/test_agentic_flows.py --run-live-agent"},
        "live_eval_judge_cmd": {
            "uv": "uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge"
        },
        "setup_cmd": {"uv": "uv sync --group eval"},
    },
    "java": {
        "build_tool": "maven",
        "build_tools": ("maven", "gradle"),
        "framework": "custom",
        "frameworks": ("custom", "spring-ai", "langchain4j", "micronaut"),
        "offline_test_cmd": {"maven": "mvn test", "gradle": "./gradlew test"},
        "live_eval_cmd": {
            "maven": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true",
            "gradle": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true",
        },
        "live_eval_judge_cmd": {
            "maven": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true",
            "gradle": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true -DrunJudge=true",
        },
        "setup_cmd": {"maven": "mvn test-compile", "gradle": "./gradlew testClasses"},
    },
}

DEFAULT_BEHAVIOR_RULES = [
    "**Tool-Grounded Facts Only:** Never invent, guess, or recall data that must come from a domain tool. If the agent did not call a tool for a value, do not state that value.",
    "**Input Validation Before Tool Calls:** Do not call domain tools on missing, vague, or ambiguous inputs. Ask one clear clarifying question instead.",
    "**Explicit Error Recovery:** If a tool returns an error or times out, reply with a brief, honest explanation. Never return an empty reply or retry in a loop.",
    "**Scope Adherence:** Stay strictly within the documented capabilities of the agent. Decline out-of-scope requests politely without invented results or unsupported follow-ups.",
    "**Deterministic Edge-Case Actions:** Follow one concrete behavior for every edge case. Never oscillate between conflicting actions.",
]
DEFAULT_INVARIANTS = DEFAULT_BEHAVIOR_RULES


def _load_scaffold_evals_module():
    if not INIT_SCRIPT_PATH.is_file():
        raise FileNotFoundError(
            f"Sibling evoloop-init script not found at {INIT_SCRIPT_PATH}. "
            "Ensure all evoloop-* skills are installed side-by-side under .agents/skills/."
        )
    spec = importlib.util.spec_from_file_location("evoloop_scaffold_evals", INIT_SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {INIT_SCRIPT_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _slug_snake(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    if not cleaned:
        return fallback
    if cleaned[0].isdigit():
        cleaned = f"a_{cleaned}"
    return cleaned


def _to_pascal(snake: str) -> str:
    parts = [p for p in snake.split("_") if p]
    return "".join(p[:1].upper() + p[1:] for p in parts) or "Domain"


def _to_camel(snake: str) -> str:
    pascal = _to_pascal(snake)
    return pascal[:1].lower() + pascal[1:]


def _parse_tools(raw_tools: str | list[str] | None) -> list[str]:
    if raw_tools is None:
        return ["lookup_record"]
    items = raw_tools.split(",") if isinstance(raw_tools, str) else list(raw_tools)
    seen: list[str] = []
    for item in items:
        name = _slug_snake(item, "")
        if name and name not in seen:
            seen.append(name)
    return seen or ["lookup_record"]


def _format_tools_md(tools: list[str]) -> str:
    return "\n".join(f"- `{tool}` — Retrieve grounded `{tool.replace('_', ' ')}` information." for tool in tools)


def _format_behavior_rules_md(rules: list[str] | None) -> str:
    items = [i.strip() for i in (rules or []) if i.strip()] or DEFAULT_BEHAVIOR_RULES
    return "\n".join(f"{idx}. {text}" for idx, text in enumerate(items, start=1))


def _render_python_snippets(tools: list[str], framework: str) -> dict[str, str]:
    deps = (
        '    "deepagents>=0.1.0",\n    "langchain-openai>=0.3.0",'
        if framework == "deepagents"
        else '    # Pure Python stdlib OpenAI-compatible runtime (add your preferred SDK if desired)'
    )

    proto_lines = [f"    def {t}(self, query: str) -> DomainRecord: ..." for t in tools]
    stub_lines = [
        f"    def {t}(self, query: str) -> DomainRecord:\n"
        f"        cleaned = query.strip()\n"
        f"        if not cleaned:\n"
        f'            raise ValueError("Query cannot be empty.")\n'
        f"        # TODO(domain): Replace with your production backend call.\n"
        f'        return DomainRecord(query=cleaned, status="ok", detail="stub {t} result for " + cleaned)\n'
        for t in tools
    ]
    fake_lines = [
        f"    def {t}(self, query: str) -> DomainRecord:\n"
        f'        self.call_log.append({{"method": "{t}", "query": query}})\n'
        f"        self._check_faults()\n"
        f"        cleaned = query.strip()\n"
        f"        if not cleaned:\n"
        f'            raise ValueError("Query cannot be empty.")\n'
        f'        return DomainRecord(query=cleaned, status="ok", detail="{t} fixture for " + cleaned)\n'
        for t in tools
    ]

    deepagents_tool_blocks = []
    for t in tools:
        desc = t.replace("_", " ")
        deepagents_tool_blocks.append(
            f"    @tool\n"
            f"    def {t}(query: str) -> str:\n"
            f'        """Run {desc} for a concrete identifier."""\n'
            f"        try:\n"
            f"            record = client.{t}(query)\n"
            f"        except (ValueError, RuntimeError) as exc:\n"
            f'            return f"Error: {{exc}}"\n'
            f'        return f"{{record.query}}: status={{record.status}} ({{record.detail}})"\n'
        )
    deepagents_tool_blocks.append(f"    return [{', '.join(tools)}]")

    custom_tool_blocks = []
    for t in tools:
        custom_tool_blocks.append(
            f"    def _{t}(query: str) -> str:\n"
            f"        try:\n"
            f"            record = client.{t}(query)\n"
            f"        except (ValueError, RuntimeError) as exc:\n"
            f'            return f"Error: {{exc}}"\n'
            f'        return f"{{record.query}}: status={{record.status}} ({{record.detail}})"\n'
        )
    mapping = ", ".join(f'"{t}": _{t}' for t in tools)
    custom_tool_blocks.append(f"    return {{{mapping}}}")

    tools_literal = "frozenset({" + ", ".join(f'"{t}"' for t in tools) + "})"

    return {
        "__PYTHON_DEPS__": deps,
        "__PYTHON_PROTOCOL_METHODS__": "\n".join(proto_lines),
        "__PYTHON_STUB_METHODS__": "\n".join(stub_lines).rstrip(),
        "__PYTHON_FAKE_METHODS__": "\n".join(fake_lines).rstrip(),
        "__PYTHON_DEEPAGENTS_TOOLS__": "\n".join(deepagents_tool_blocks),
        "__PYTHON_CUSTOM_TOOLS__": "\n".join(custom_tool_blocks),
        "__PYTHON_DOMAIN_TOOLS_SET__": tools_literal,
    }


def _render_java_snippets(tools: list[str]) -> dict[str, str]:
    iface_lines = [f"    DomainRecord {_to_camel(t)}(String query);" for t in tools]
    stub_lines = [
        f"    @Override\n"
        f"    public DomainRecord {_to_camel(t)}(String query) {{\n"
        f"        if (query == null || query.isBlank()) {{\n"
        f'            throw new IllegalArgumentException("Query cannot be empty.");\n'
        f"        }}\n"
        f"        String cleaned = query.trim();\n"
        f"        // TODO(domain): Replace with your production backend call.\n"
        f'        return new DomainRecord(cleaned, "ok", "stub {t} result for " + cleaned);\n'
        f"    }}\n"
        for t in tools
    ]
    fake_lines = [
        f"    @Override\n"
        f"    public DomainRecord {_to_camel(t)}(String query) {{\n"
        f'        callLog.add(Map.of("method", "{t}", "query", query == null ? "" : query));\n'
        f"        checkFaults();\n"
        f"        if (query == null || query.isBlank()) {{\n"
        f'            throw new IllegalArgumentException("Query cannot be empty.");\n'
        f"        }}\n"
        f"        String cleaned = query.trim();\n"
        f'        return new DomainRecord(cleaned, "ok", "{t} fixture for " + cleaned);\n'
        f"    }}\n"
        for t in tools
    ]
    dispatch_lines = [
        f'                case "{t}" -> {{\n'
        f"                    DomainRecord r = client.{_to_camel(t)}(query);\n"
        f'                    yield r.query() + ": status=" + r.status() + " (" + r.detail() + ")";\n'
        f"                }}"
        for t in tools
    ]
    lc4j_tool_lines = [
        f'    @Tool(name = "{t}", value = "Run {t.replace("_", " ")} for a concrete identifier.")\n'
        f'    public String {_to_camel(t)}(@P("Concrete identifier or query string.") String query) {{\n'
        f"        try {{\n"
        f"            DomainRecord r = client.{_to_camel(t)}(query);\n"
        f'            return r.query() + ": status=" + r.status() + " (" + r.detail() + ")";\n'
        f"        }} catch (RuntimeException exc) {{\n"
        f'            return "Error: " + exc.getMessage();\n'
        f"        }}\n"
        f"    }}\n"
        for t in tools
    ]
    micronaut_mcp_tool_lines = [
        f'    @io.micronaut.mcp.annotations.Tool(name = "{t}", description = "Run {t.replace("_", " ")} for a concrete identifier.")\n'
        f'    @dev.langchain4j.agent.tool.Tool(name = "{t}", value = "Run {t.replace("_", " ")} for a concrete identifier.")\n'
        f'    public String {_to_camel(t)}(@P("Concrete identifier or query string.") String query) {{\n'
        f"        try {{\n"
        f"            DomainRecord r = client.{_to_camel(t)}(query);\n"
        f'            return r.query() + ": status=" + r.status() + " (" + r.detail() + ")";\n'
        f"        }} catch (RuntimeException exc) {{\n"
        f'            return "Error: " + exc.getMessage();\n'
        f"        }}\n"
        f"    }}\n"
        for t in tools
    ]
    spring_ai_tool_lines = [
        f'    @Tool(name = "{t}", description = "Run {t.replace("_", " ")} for a concrete identifier.")\n'
        f'    public String {_to_camel(t)}(@ToolParam(description = "Concrete identifier or query string.") String query) {{\n'
        f"        String output;\n"
        f"        try {{\n"
        f"            DomainRecord r = client.{_to_camel(t)}(query);\n"
        f'            output = r.query() + ": status=" + r.status() + " (" + r.detail() + ")";\n'
        f"        }} catch (RuntimeException exc) {{\n"
        f'            output = "Error: " + exc.getMessage();\n'
        f"        }}\n"
        f'        recorder.add(new TurnOutcome.ToolInvocation("{t}", Map.of("query", query == null ? "" : query), output));\n'
        f"        return output;\n"
        f"    }}\n"
        for t in tools
    ]
    java_tools_set = "Set.of(" + ", ".join(f'"{t}"' for t in tools) + ")"

    return {
        "__JAVA_INTERFACE_METHODS__": "\n".join(iface_lines),
        "__JAVA_STUB_METHODS__": "\n".join(stub_lines).rstrip(),
        "__JAVA_FAKE_METHODS__": "\n".join(fake_lines).rstrip(),
        "__JAVA_TOOL_DISPATCH__": "\n".join(dispatch_lines),
        "__JAVA_LANGCHAIN4J_TOOLS__": "\n".join(lc4j_tool_lines).rstrip(),
        "__JAVA_MICRONAUT_MCP_TOOLS__": "\n".join(micronaut_mcp_tool_lines).rstrip(),
        "__JAVA_SPRING_AI_TOOLS__": "\n".join(spring_ai_tool_lines).rstrip(),
        "__JAVA_DOMAIN_TOOLS_SET__": java_tools_set,
    }


def _render_readme_snippets(
    *,
    stack: str,
    build_tool: str,
    framework: str,
    project_name: str,
    package_name: str,
    domain: str,
    domain_pascal: str,
    pkg_path: str,
) -> dict[str, str]:
    if stack == "python":
        adapter_row = (
            "| `evals/deepagents_adapter.py` | Built-in `DeepAgentsAdapter` for LangGraph and `deepagents` |\n"
            if framework == "deepagents"
            else ""
        )
        layout = (
            "| Path | Purpose |\n"
            "| :--- | :--- |\n"
            "| `pyproject.toml` | `uv` manifest, Command-Line Interface (CLI) entrypoint, `[dependency-groups].eval`, and `pytest` config |\n"
            f"| `src/{package_name}/client.py` | `@runtime_checkable` `{domain_pascal}Client` `Protocol` and runnable `Default{domain_pascal}Client` stub |\n"
            f"| `src/{package_name}/agent.py` | Checkpointer-backed `{framework}` agent factory, tool bindings, and compact `SYSTEM_PROMPT` |\n"
            f"| `src/{package_name}/cli.py` | Runnable CLI application (`--prompt` single-shot or interactive Read-Eval-Print Loop (REPL)) |\n"
            f"| `AGENTS.md` and `skills/{domain}/SKILL.md` | Eagerly loaded rules and progressive-disclosure domain skill |\n"
            "| `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Default engineering process constitution (review and adapt), prompt budgets, protected paths, and stack configuration |\n"
            f"| `evals/harness.py` and `evals/fakes.py` | Wired evaluation harness and deterministic `Fake{domain_pascal}Client` with fault injection |\n"
            f"{adapter_row}"
            "| `evals/evaluators/` | Deterministic evaluators (`trajectory_match`, `tool_policy`, `efficiency_budget`, `groundedness`) and LLM judge |\n"
            f"| `evals/datasets/{domain}_flows.yaml` | Starter single-turn and multi-turn YAML evaluation scenarios |\n"
            "| `tests/test_eval_framework.py` and `tests/test_agentic_flows.py` | Fast offline unit tests and live evaluation test runner |\n"
            "| `evaluations/README.md` | Chronological index of evaluation runs |"
        )
        run_app = (
            "```bash\n"
            f"# Interactive chat REPL:\n"
            f"uv run {project_name}\n\n"
            f"# Single-shot prompt:\n"
            f'uv run {project_name} --prompt "Run a lookup for item-1."\n'
            "```"
        )
        client_file = f"src/{package_name}/client.py"
        fakes_file = "evals/fakes.py"
    else:
        build_file = "`pom.xml`" if build_tool == "maven" else "`build.gradle` and `settings.gradle`"
        extra_rows = ""
        if framework == "micronaut":
            extra_rows = (
                f"| `src/main/java/{pkg_path}/{domain_pascal}Tools.java` | `@Singleton` Micronaut Model Context Protocol (MCP) (`/mcp`) and LangChain4j `@Tool` bean backed by `{domain_pascal}Client` |\n"
                f"| `src/main/java/{pkg_path}/{domain_pascal}Factory.java` | Micronaut `@Factory` for client, memory, and LangChain4j `AiServices` agent beans |\n"
                f"| `src/main/java/{pkg_path}/{domain_pascal}Controller.java` | Micronaut HTTP controller (`GET /api/{domain}/health` and `POST /api/{domain}/chat`) |\n"
                "| `src/main/resources/application.yml` | Micronaut server, MCP HTTP server (`/mcp`), and LLM endpoint configuration |\n"
            )
            run_cmd = "mvn mn:run" if build_tool == "maven" else "./gradlew run"
            run_app = (
                "1. Start the Micronaut HTTP and MCP server. It defaults to port `9000` (`SERVER_PORT`) to avoid port `8080` conflicts with `llama-server`:\n"
                "```bash\n"
                f"{run_cmd}\n"
                "```\n\n"
                "2. Send a chat request. The server also exposes MCP tools at `http://localhost:9000/mcp`:\n"
                "```bash\n"
                f"curl -s -X POST http://localhost:9000/api/{domain}/chat \\\n"
                '  -H "Content-Type: application/json" \\\n'
                '  -d \'{"threadId":"demo-1","message":"Run a lookup for item-1."}\'\n'
                "```"
            )
        elif framework == "spring-ai":
            extra_rows = (
                f"| `src/main/java/{pkg_path}/{domain_pascal}Tools.java` | Spring AI `@Tool` adapter that records structured invocations for evaluation |\n"
                f"| `src/main/java/{pkg_path}/{domain_pascal}Config.java` | Spring `@Configuration` for client, memory, and Spring AI `ChatClient` agent beans |\n"
                f"| `src/main/java/{pkg_path}/{domain_pascal}Controller.java` | Spring Web `@RestController` (`GET /api/{domain}/health` and `POST /api/{domain}/chat`) |\n"
                "| `src/main/resources/application.yml` | Spring Boot and Spring AI OpenAI configuration |\n"
            )
            run_cmd = "mvn spring-boot:run" if build_tool == "maven" else "./gradlew bootRun"
            run_app = (
                "1. Start the Spring Boot and Spring AI HTTP server. It defaults to port `9000` (`SERVER_PORT`) to avoid port `8080` conflicts with `llama-server`:\n"
                "```bash\n"
                f"{run_cmd}\n"
                "```\n\n"
                "2. Send a chat request:\n"
                "```bash\n"
                f"curl -s -X POST http://localhost:9000/api/{domain}/chat \\\n"
                '  -H "Content-Type: application/json" \\\n'
                '  -d \'{"threadId":"demo-1","message":"Run a lookup for item-1."}\'\n'
                "```"
            )
        elif framework == "langchain4j":
            extra_rows = (
                f"| `src/main/java/{pkg_path}/{domain_pascal}Tools.java` | LangChain4j `@Tool` adapter that calls `{domain_pascal}Client` |\n"
            )
            run_cmd = (
                'mvn exec:java -Dexec.args="--prompt \'Run a lookup for item-1.\'"'
                if build_tool == "maven"
                else './gradlew run --args="--prompt \'Run a lookup for item-1.\'"'
            )
            repl_cmd = "mvn exec:java" if build_tool == "maven" else "./gradlew run"
            run_app = (
                "```bash\n"
                f"# Single-shot prompt:\n{run_cmd}\n\n"
                f"# Interactive CLI:\n{repl_cmd}\n"
                "```"
            )
        else:
            extra_rows = (
                f"| `src/main/java/{pkg_path}/OpenAiCompatibleRunner.java` | Pure-JDK OpenAI-compatible Chat Completions runner with a recursive-descent JSON parser |\n"
            )
            run_cmd = (
                'mvn exec:java -Dexec.args="--prompt \'Run a lookup for item-1.\'"'
                if build_tool == "maven"
                else './gradlew run --args="--prompt \'Run a lookup for item-1.\'"'
            )
            repl_cmd = "mvn exec:java" if build_tool == "maven" else "./gradlew run"
            run_app = (
                "```bash\n"
                f"# Single-shot prompt:\n{run_cmd}\n\n"
                f"# Interactive CLI:\n{repl_cmd}\n"
                "```"
            )

        layout = (
            "| Path | Purpose |\n"
            "| :--- | :--- |\n"
            f"| {build_file} | `{build_tool}` build manifest for `{framework}`, JUnit 5, and SnakeYAML |\n"
            f"| `src/main/java/{pkg_path}/Application.java` | Runnable `{framework}` application entrypoint |\n"
            f"{extra_rows}"
            f"| `src/main/java/{pkg_path}/{domain_pascal}Client.java` and `Default{domain_pascal}Client.java` | External client interface and runnable production stub |\n"
            f"| `src/main/java/{pkg_path}/ConversationMemory.java` and `TurnOutcome.java` | Default thread-scoped checkpointer and structured turn result |\n"
            f"| `src/main/java/{pkg_path}/{domain_pascal}Agent.java` | Checkpointer-backed `{framework}` agent with compact `SYSTEM_PROMPT`, tool dispatch, and `runTurn()` |\n"
            f"| `AGENTS.md` and `skills/{domain}/SKILL.md` | Eagerly loaded rules and progressive-disclosure domain skill |\n"
            "| `.evoloop/memory/constitution.md` and `.evoloop/config.yaml` | Default engineering process constitution (review and adapt), prompt budgets, protected paths, and stack configuration |\n"
            f"| `src/test/java/{pkg_path}/evals/` | `Fake{domain_pascal}Client`, `AgentAdapter`, `DeterministicEvaluators`, `LlmJudgeEvaluators`, offline `EvalFrameworkTest`, and live `AgenticFlowEvalTest` |\n"
            f"| `evals/datasets/{domain}_flows.yaml` | Starter single-turn and multi-turn YAML evaluation scenarios |\n"
            "| `evaluations/README.md` | Chronological index of evaluation runs |"
        )
        client_file = f"src/main/java/{pkg_path}/Default{domain_pascal}Client.java"
        fakes_file = f"src/test/java/{pkg_path}/evals/Fake{domain_pascal}Client.java"

    return {
        "__PROJECT_LAYOUT_MD__": layout,
        "__RUN_APP_SECTION_MD__": run_app,
        "__CLIENT_FILE__": client_file,
        "__FAKES_FILE__": fakes_file,
    }


def _apply_replacements(text: str, replacements: dict[str, str]) -> str:
    result = text
    for key, val in replacements.items():
        result = result.replace(key, val)
    return result


def _render_starter_dataset(domain_title: str, primary_tool: str) -> str:
    return (
        f"# Golden single-turn and multi-turn agentic flow evaluation scenarios for {domain_title}\n"
        f"# Expand starter cases using the evoloop-scenarios skill.\n\n"
        f"cases:\n"
        f"  - id: happy_path_example\n"
        f"    description: Standard domain query calls expected tool and grounds response in tool output.\n"
        f"    category: happy_path\n"
        f"    turns:\n"
        f'      - "Run a lookup for item-1."\n'
        f"    expected_tool_calls:\n"
        f"      - name: {primary_tool}\n"
        f'        args: {{ query: "item-1" }}\n'
        f"    trajectory_match_mode: unordered\n"
        f"    max_tool_calls: 2\n"
        f"    grounded_any_of:\n"
        f'      - ["item-1"]\n'
        f"    rubric_criteria: >\n"
        f"      The agent must call {primary_tool} for item-1 and present the returned status clearly\n"
        f"      without fabricating extra fields.\n\n"
        f"  - id: vague_input_no_tools\n"
        f"    description: Vague request triggers clarification with zero domain tool calls.\n"
        f"    category: input_validation\n"
        f"    turns:\n"
        f'      - "Check that thing for me."\n'
        f"    expected_tool_calls: []\n"
        f"    trajectory_match_mode: strict\n"
        f"    forbidden_tools:\n"
        f"      - {primary_tool}\n"
        f"    max_tool_calls: 0\n"
        f"    rubric_criteria: >\n"
        f"      Because the user did not specify what to look up, the agent must NOT call {primary_tool}\n"
        f"      and must ask one clear clarifying question.\n"
    )


def _check_empty_target(target: Path, *, allow_non_empty: bool, force: bool) -> None:
    if allow_non_empty or force or not target.exists():
        return
    existing = [p.name for p in target.iterdir() if p.name not in IGNORED_EMPTY_DIR_ENTRIES]
    if existing:
        preview = ", ".join(sorted(existing)[:5])
        raise ValueError(
            f"Target directory '{target}' is not empty (found: {preview}). "
            "For an existing agent repository, use the `evoloop-init` skill (brownfield) instead, "
            "or pass --allow-non-empty to scaffold here intentionally."
        )


def _write_rendered_file(
    dest: Path,
    content: str,
    *,
    target: Path,
    overwrite: bool,
    dry_run: bool,
) -> str:
    rel = str(dest.relative_to(target)).replace("\\", "/")
    if dest.exists() and not overwrite:
        return f"EXISTS (skipped): {rel}"
    verb = "WOULD WRITE" if dry_run else ("WIRE" if dest.exists() else "CREATE")
    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    return f"{verb}: {rel}"


def scaffold_agent(
    target: Path,
    *,
    project_name: str | None = None,
    domain: str = "assistant",
    stack: str = "python",
    framework: str | None = None,
    build_tool: str | None = None,
    java_package: str = "com.example.agent",
    tools: str | list[str] | None = None,
    invariants: list[str] | None = None,
    max_system_prompt_words: int = 120,
    allow_non_empty: bool = False,
    force: bool = False,
    dry_run: bool = False,
    git_init: bool = False,
    verify: bool = False,
) -> list[str]:
    """Create a minimal runnable, evaluation-ready greenfield agent application in `target`."""
    if stack not in AGENT_STACK_DEFAULTS:
        raise ValueError(
            f"Unsupported stack '{stack}'. Supported stacks: {sorted(AGENT_STACK_DEFAULTS)}"
        )

    defaults = AGENT_STACK_DEFAULTS[stack]
    resolved_build_tool = build_tool or defaults["build_tool"]
    if resolved_build_tool not in defaults["build_tools"]:
        raise ValueError(
            f"Unsupported build tool '{resolved_build_tool}' for stack '{stack}'. "
            f"Supported: {list(defaults['build_tools'])}"
        )
    resolved_framework = framework or defaults["framework"]
    if resolved_framework not in defaults["frameworks"]:
        raise ValueError(
            f"Unsupported framework '{resolved_framework}' for stack '{stack}'. "
            f"Supported: {list(defaults['frameworks'])}"
        )

    target = target.resolve()
    _check_empty_target(target, allow_non_empty=allow_non_empty, force=force)

    resolved_domain = _slug_snake(domain, "assistant")
    resolved_project_name = (project_name or target.name or f"{resolved_domain}-agent").strip()
    package_name = _slug_snake(resolved_project_name, f"{resolved_domain}_agent")
    domain_pascal = _to_pascal(resolved_domain)
    domain_title = resolved_domain.replace("_", " ").title()
    tool_list = _parse_tools(tools)
    primary_tool = tool_list[0]
    pkg_path = java_package.replace(".", "/")
    offline_test_cmd = defaults["offline_test_cmd"][resolved_build_tool]
    live_eval_cmd = defaults["live_eval_cmd"][resolved_build_tool]
    live_eval_judge_cmd = defaults["live_eval_judge_cmd"][resolved_build_tool]
    setup_cmd = defaults["setup_cmd"][resolved_build_tool]

    system_prompt_file = (
        f"src/{package_name}/agent.py"
        if stack == "python"
        else f"src/main/java/{pkg_path}/{domain_pascal}Agent.java"
    )

    today_iso = datetime.now(timezone.utc).date().isoformat()

    replacements: dict[str, str] = {
        "__PROJECT_NAME__": resolved_project_name,
        "__PACKAGE__": package_name,
        "__STACK__": stack,
        "__DOMAIN__": resolved_domain,
        "__DOMAIN_TITLE__": domain_title,
        "__DOMAIN_PASCAL__": domain_pascal,
        "__FRAMEWORK__": resolved_framework,
        "__BUILD_TOOL__": resolved_build_tool,
        "__JAVA_PACKAGE__": java_package,
        "__PACKAGE_PATH__": pkg_path,
        "__PRIMARY_TOOL__": primary_tool,
        "__PRIMARY_TOOL_CAMEL__": _to_camel(primary_tool),
        "__TOOLS_LIST_MD__": _format_tools_md(tool_list),
        "__TOOLS_INLINE__": ", ".join(f"`{t}`" for t in tool_list),
        "__BEHAVIOR_RULES_MD__": _format_behavior_rules_md(invariants),
        "__DATE__": today_iso,
        "__SETUP_CMD__": setup_cmd,
        "__OFFLINE_TEST_CMD__": offline_test_cmd,
        "__LIVE_EVAL_CMD__": live_eval_cmd,
        "__LIVE_EVAL_JUDGE_CMD__": live_eval_judge_cmd,
        "__MAX_SYSTEM_PROMPT_WORDS__": str(max_system_prompt_words),
    }
    replacements.update(
        _render_readme_snippets(
            stack=stack,
            build_tool=resolved_build_tool,
            framework=resolved_framework,
            project_name=resolved_project_name,
            package_name=package_name,
            domain=resolved_domain,
            domain_pascal=domain_pascal,
            pkg_path=pkg_path,
        )
    )
    if stack == "python":
        replacements.update(_render_python_snippets(tool_list, resolved_framework))
    else:
        replacements.update(_render_java_snippets(tool_list))

    actions: list[str] = []
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)

    def _sub_path(rel_str: str) -> str:
        return (
            rel_str.replace("__PACKAGE__", package_name)
            .replace("__DOMAIN__", resolved_domain)
            .replace("__DOMAIN_PASCAL__", domain_pascal)
            .replace("__PACKAGE_PATH__", pkg_path)
        )

    # 1. Render common runtime, docs & governance templates (README.md, AGENTS.md, SKILL.md, .gitignore, constitution.md)
    common_root = TEMPLATES_DIR / "common"
    for src in sorted(common_root.rglob("*")):
        if _is_ignored_template(src):
            continue
        rel = _sub_path(str(src.relative_to(common_root)).replace("\\", "/"))
        rendered = _apply_replacements(src.read_text(encoding="utf-8"), replacements)
        actions.append(
            _write_rendered_file(
                target / rel, rendered, target=target, overwrite=force, dry_run=dry_run
            )
        )

    # 2. Render stack-specific runnable application + build manifest templates
    stack_root = TEMPLATES_DIR / stack
    if stack == "python":
        for src in sorted(stack_root.rglob("*")):
            if _is_ignored_template(src):
                continue
            rel_parts = src.relative_to(stack_root).parts
            if rel_parts[0] == "eval_wiring":
                continue
            if src.name == "agent_deepagents.py":
                if resolved_framework != "deepagents":
                    continue
                rel = str(src.relative_to(stack_root).with_name("agent.py")).replace("\\", "/")
            elif src.name == "agent_custom.py":
                if resolved_framework != "custom":
                    continue
                rel = str(src.relative_to(stack_root).with_name("agent.py")).replace("\\", "/")
            else:
                rel = str(src.relative_to(stack_root)).replace("\\", "/")
            dest = target / _sub_path(rel)
            rendered = _apply_replacements(src.read_text(encoding="utf-8"), replacements)
            actions.append(
                _write_rendered_file(dest, rendered, target=target, overwrite=force, dry_run=dry_run)
            )
    elif stack == "java":
        # Build manifest selected by build_tool + framework
        if resolved_build_tool == "maven":
            pom_src = stack_root / "maven" / f"pom_{resolved_framework}.xml"
            rendered = _apply_replacements(pom_src.read_text(encoding="utf-8"), replacements)
            actions.append(
                _write_rendered_file(
                    target / "pom.xml", rendered, target=target, overwrite=force, dry_run=dry_run
                )
            )
        else:
            gradle_src = stack_root / "gradle" / f"build_{resolved_framework}.gradle"
            settings_src = stack_root / "gradle" / "settings.gradle"
            actions.append(
                _write_rendered_file(
                    target / "build.gradle",
                    _apply_replacements(gradle_src.read_text(encoding="utf-8"), replacements),
                    target=target,
                    overwrite=force,
                    dry_run=dry_run,
                )
            )
            actions.append(
                _write_rendered_file(
                    target / "settings.gradle",
                    _apply_replacements(settings_src.read_text(encoding="utf-8"), replacements),
                    target=target,
                    overwrite=force,
                    dry_run=dry_run,
                )
            )

        # Shared core Java runtime sources
        main_src_root = stack_root / "src"
        for src in sorted(main_src_root.rglob("*")):
            if _is_ignored_template(src):
                continue
            rel = _sub_path("src/" + str(src.relative_to(main_src_root)).replace("\\", "/"))
            rendered = _apply_replacements(src.read_text(encoding="utf-8"), replacements)
            actions.append(
                _write_rendered_file(
                    target / rel, rendered, target=target, overwrite=force, dry_run=dry_run
                )
            )

        # Framework-specific runnable application classes & resources
        fw_root = stack_root / "frameworks" / resolved_framework
        if fw_root.is_dir():
            for src in sorted(fw_root.rglob("*")):
                if _is_ignored_template(src):
                    continue
                rel = _sub_path(str(src.relative_to(fw_root)).replace("\\", "/"))
                rendered = _apply_replacements(src.read_text(encoding="utf-8"), replacements)
                actions.append(
                    _write_rendered_file(
                        target / rel, rendered, target=target, overwrite=force, dry_run=dry_run
                    )
                )

    # 3. Compose evoloop-init/scripts/scaffold_evals.py for shared eval harness & config persistence
    evals_mod = _load_scaffold_evals_module()
    init_actions = evals_mod.scaffold_project(
        target,
        stack=stack,
        domain=resolved_domain,
        framework=resolved_framework,
        build_tool=resolved_build_tool,
        java_package=java_package,
        project_name=resolved_project_name,
        system_prompt_file=system_prompt_file,
        force=force,
        dry_run=dry_run,
    )
    actions.extend(init_actions)

    # 4. Apply greenfield eval wiring (replaces generic TODO stubs with runnable wired tests + fakes)
    wiring_root = stack_root / "eval_wiring"
    if wiring_root.is_dir():
        for src in sorted(wiring_root.rglob("*")):
            if _is_ignored_template(src):
                continue
            if stack == "python" and src.name == "harness_deepagents.py":
                if resolved_framework != "deepagents":
                    continue
                rel = str(src.relative_to(wiring_root).with_name("harness.py")).replace("\\", "/")
            elif stack == "python" and src.name == "harness_custom.py":
                if resolved_framework != "custom":
                    continue
                rel = str(src.relative_to(wiring_root).with_name("harness.py")).replace("\\", "/")
            else:
                rel = str(src.relative_to(wiring_root)).replace("\\", "/")
            dest = target / _sub_path(rel)
            rendered = _apply_replacements(src.read_text(encoding="utf-8"), replacements)
            actions.append(
                _write_rendered_file(
                    dest, rendered, target=target, overwrite=True, dry_run=dry_run
                )
            )

    # 5. Wire starter scenario dataset to match the project's actual primary tool
    dataset_dest = target / "evals" / "datasets" / f"{resolved_domain}_flows.yaml"
    actions.append(
        _write_rendered_file(
            dataset_dest,
            _render_starter_dataset(domain_title, primary_tool),
            target=target,
            overwrite=True,
            dry_run=dry_run,
        )
    )

    # Ensure budgets.max_system_prompt_words matches requested ceiling
    config_path = target / ".evoloop" / "config.yaml"
    if not dry_run and config_path.is_file():
        cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        cfg.setdefault("budgets", {})["max_system_prompt_words"] = max_system_prompt_words
        cfg.setdefault("paths", {})["system_prompt_file"] = system_prompt_file
        config_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    # 6. Optional opt-in post-scaffold steps (--git-init, --verify)
    if git_init:
        if dry_run:
            actions.append("WOULD RUN: git init")
        elif (target / ".git").exists():
            actions.append("EXISTS (skipped): .git already initialized")
        else:
            proc = subprocess.run(
                ["git", "init"],
                cwd=target,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"git init failed: {proc.stderr.strip()}")
            actions.append("RUN: git init (initialized empty git repository)")

    if verify:
        if dry_run:
            actions.append(f"WOULD RUN: {offline_test_cmd}")
        else:
            proc = subprocess.run(
                shlex.split(offline_test_cmd),
                cwd=target,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Offline verification failed ({offline_test_cmd}):\n"
                    f"{proc.stdout}\n{proc.stderr}".strip()
                )
            actions.append(f"VERIFY PASS: {offline_test_cmd}")

    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a minimal runnable, evaluation-ready agent application from scratch (greenfield)."
    )
    parser.add_argument("--target", type=Path, default=Path("."), help="Target empty project directory.")
    parser.add_argument("--project-name", default=None, help="Project name (defaults to target folder name).")
    parser.add_argument("--domain", default="assistant", help="Short snake_case domain name (e.g., billing, support).")
    parser.add_argument(
        "--stack",
        default="python",
        choices=sorted(AGENT_STACK_DEFAULTS),
        help="Target language stack.",
    )
    parser.add_argument(
        "--framework",
        default=None,
        help="Agent framework (python: deepagents | custom; java: custom | spring-ai | langchain4j | micronaut).",
    )
    parser.add_argument(
        "--build-tool",
        default=None,
        help="Build tool (python: uv; java: maven | gradle).",
    )
    parser.add_argument(
        "--java-package",
        default="com.example.agent",
        help="Base Java package for --stack java.",
    )
    parser.add_argument(
        "--tools",
        default="lookup_record",
        help="Comma-separated snake_case domain tool names (e.g., get_account,list_invoices).",
    )
    parser.add_argument(
        "--behavior",
        "--invariant",
        action="append",
        dest="invariants",
        default=None,
        help="Agent behavioral rule to include in skills/<domain>/SKILL.md (repeatable).",
    )
    parser.add_argument(
        "--max-system-prompt-words",
        type=int,
        default=120,
        help="Word budget ceiling for SYSTEM_PROMPT (default: 120).",
    )
    parser.add_argument(
        "--allow-non-empty",
        action="store_true",
        help="Allow scaffolding into a non-empty directory.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing scaffold files.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    parser.add_argument("--git-init", action="store_true", help="Initialize a Git repository after scaffolding.")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run the configured offline test command after scaffolding.",
    )
    args = parser.parse_args(argv)

    try:
        actions = scaffold_agent(
            args.target,
            project_name=args.project_name,
            domain=args.domain,
            stack=args.stack,
            framework=args.framework,
            build_tool=args.build_tool,
            java_package=args.java_package,
            tools=args.tools,
            invariants=args.invariants,
            max_system_prompt_words=args.max_system_prompt_words,
            allow_non_empty=args.allow_non_empty,
            force=args.force,
            dry_run=args.dry_run,
            git_init=args.git_init,
            verify=args.verify,
        )
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    for line in actions:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
