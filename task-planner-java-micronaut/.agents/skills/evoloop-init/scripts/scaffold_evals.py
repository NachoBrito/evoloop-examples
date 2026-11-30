#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Scaffold the evoloop evaluation framework for a selected stack (python | java) and persist stack config."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import yaml

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

EVAL_DEPS = [
    "agentevals>=0.0.9",
    "arize-phoenix-evals>=3.10.0",
    "openai>=1.0.0",
    "pytest>=9.2.0",
    "pytest-asyncio>=1.5.0",
    "pyyaml>=6.0.3",
]

STACK_DEFAULTS: dict[str, dict[str, Any]] = {
    "python": {
        "build_tool": "uv",
        "framework": "deepagents",
        "report_format": "pytest",
        "paths": {
            "constitution": ".evoloop/memory/constitution.md",
            "harness": "evals/harness.py",
            "fakes": "evals/fakes.py",
            "offline_tests": "tests/test_eval_framework.py",
            "live_tests": "tests/test_agentic_flows.py",
        },
        "commands": {
            "offline_test": "uv run pytest",
            "live_eval": "uv run pytest tests/test_agentic_flows.py --run-live-agent",
            "live_eval_with_judge": "uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge",
        },
        "governance": {
            "mutable_paths": [
                "src/**",
                "skills/**",
                "AGENTS.md",
                "evals/harness.py",
                "evals/fakes.py",
                "tests/test_eval_framework.py",
            ],
            "protected_paths": [
                ".evoloop/memory/constitution.md",
                ".evoloop/config.yaml",
                "evals/datasets/**",
                "tests/test_agentic_flows.py",
            ],
            "evaluator_paths": [
                "evals/evaluators/**",
            ],
        },
    },
    "java": {
        "build_tool": "maven",
        "framework": "custom",
        "report_format": "junit-xml",
        "paths": {
            "constitution": ".evoloop/memory/constitution.md",
            "harness": "src/test/java/__PACKAGE_PATH__/evals/AgentAdapter.java",
            "offline_tests": "src/test/java/__PACKAGE_PATH__/evals/EvalFrameworkTest.java",
            "live_tests": "src/test/java/__PACKAGE_PATH__/evals/AgenticFlowEvalTest.java",
            "junit_reports_dir": "target/surefire-reports",
        },
        "commands": {
            "offline_test": "mvn test",
            "live_eval": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true",
            "live_eval_with_judge": "mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true",
        },
        "governance": {
            "mutable_paths": [
                "src/main/**",
                "skills/**",
                "AGENTS.md",
                "src/test/java/__PACKAGE_PATH__/evals/EvalFrameworkTest.java",
            ],
            "protected_paths": [
                ".evoloop/memory/constitution.md",
                ".evoloop/config.yaml",
                "evals/datasets/**",
                "src/test/java/__PACKAGE_PATH__/evals/AgenticFlowEvalTest.java",
            ],
            "evaluator_paths": [
                "src/test/java/__PACKAGE_PATH__/evals/DeterministicEvaluators.java",
                "src/test/java/__PACKAGE_PATH__/evals/LlmJudgeEvaluators.java",
            ],
        },
    },
}


def _find_java_package_and_agent(target: Path) -> tuple[str | None, str | None]:
    java_root = target / "src" / "main" / "java"
    if not java_root.is_dir():
        return None, None

    packages: list[str] = []
    agent_file: str | None = None
    first_java: str | None = None
    for java_file in sorted(java_root.rglob("*.java")):
        rel = str(java_file.relative_to(target)).replace("\\", "/")
        if first_java is None:
            first_java = rel
        if agent_file is None and "agent" in java_file.stem.lower():
            agent_file = rel
        try:
            text = java_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        match = re.search(r"^\s*package\s+([a-zA-Z0-9_.]+)\s*;", text, re.MULTILINE)
        if match:
            packages.append(match.group(1))

    base_pkg = min(packages, key=lambda p: (p.count("."), len(p))) if packages else None
    return base_pkg, agent_file or first_java


def _find_python_agent_file(target: Path) -> str | None:
    search_roots = [target / "src"] if (target / "src").is_dir() else [target]
    candidates: list[Path] = []
    for root in search_roots:
        for py_file in sorted(root.rglob("*.py")):
            parts = py_file.relative_to(target).parts
            if any(p.startswith(".") or p in {"evals", "tests", "__pycache__", ".venv"} for p in parts):
                continue
            if py_file.name == "__init__.py":
                continue
            if "agent" in py_file.stem.lower():
                return str(py_file.relative_to(target)).replace("\\", "/")
            candidates.append(py_file)
    if candidates:
        return str(candidates[0].relative_to(target)).replace("\\", "/")
    return None


def detect_project(target: Path) -> dict[str, Any]:
    """Inspect an existing repository (read-only) to infer stack, build tool, framework, and entry points."""
    target = target.resolve()
    info: dict[str, Any] = {
        "target": str(target),
        "has_manifest": False,
        "manifest_file": None,
        "is_empty_project": False,
        "project_name": target.name,
        "stack": None,
        "build_tool": None,
        "framework": None,
        "java_package": None,
        "system_prompt_file": None,
        "has_agents_md": (target / "AGENTS.md").is_file(),
        "has_skills_dir": (target / "skills").is_dir(),
        "has_evoloop_config": (target / ".evoloop" / "config.yaml").is_file(),
        "has_evoloop_constitution": (target / ".evoloop" / "memory" / "constitution.md").is_file(),
        "suggested_skill": "evoloop-init",
    }

    pyproject = target / "pyproject.toml"
    pom_xml = target / "pom.xml"
    gradle_groovy = target / "build.gradle"
    gradle_kts = target / "build.gradle.kts"

    if pyproject.is_file():
        info["has_manifest"] = True
        info["manifest_file"] = "pyproject.toml"
        info["stack"] = "python"
        info["build_tool"] = "uv"
        raw = pyproject.read_text(encoding="utf-8", errors="ignore")
        try:
            data = tomllib.loads(raw)
        except Exception:
            data = {}
        proj = data.get("project") or {}
        if isinstance(proj.get("name"), str) and proj["name"].strip():
            info["project_name"] = proj["name"].strip()
        deps = [str(d).lower() for d in (proj.get("dependencies") or [])]
        if any("deepagents" in d for d in deps) or "deepagents" in raw.lower():
            info["framework"] = "deepagents"
        else:
            info["framework"] = "custom"
        info["system_prompt_file"] = _find_python_agent_file(target)
        return info

    if pom_xml.is_file():
        info["has_manifest"] = True
        info["manifest_file"] = "pom.xml"
        info["stack"] = "java"
        info["build_tool"] = "maven"
        raw = pom_xml.read_text(encoding="utf-8", errors="ignore")
        artifact_match = re.search(r"<artifactId>\s*([^<\s]+)\s*</artifactId>", raw)
        if artifact_match:
            info["project_name"] = artifact_match.group(1)
        lower = raw.lower()
        if "micronaut" in lower:
            info["framework"] = "micronaut"
        elif "spring-ai" in lower:
            info["framework"] = "spring-ai"
        elif "langchain4j" in lower:
            info["framework"] = "langchain4j"
        else:
            info["framework"] = "custom"
        java_pkg, agent_file = _find_java_package_and_agent(target)
        info["java_package"] = java_pkg
        info["system_prompt_file"] = agent_file
        return info

    if gradle_groovy.is_file() or gradle_kts.is_file():
        manifest = gradle_kts if gradle_kts.is_file() else gradle_groovy
        info["has_manifest"] = True
        info["manifest_file"] = manifest.name
        info["stack"] = "java"
        info["build_tool"] = "gradle"
        raw = manifest.read_text(encoding="utf-8", errors="ignore")
        for settings_name in ("settings.gradle.kts", "settings.gradle"):
            settings_path = target / settings_name
            if settings_path.is_file():
                s_raw = settings_path.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r"""rootProject\.name\s*=\s*['"]([^'"]+)['"]""", s_raw)
                if m:
                    info["project_name"] = m.group(1)
                    break
        lower = raw.lower()
        if "micronaut" in lower:
            info["framework"] = "micronaut"
        elif "spring-ai" in lower:
            info["framework"] = "spring-ai"
        elif "langchain4j" in lower:
            info["framework"] = "langchain4j"
        else:
            info["framework"] = "custom"
        java_pkg, agent_file = _find_java_package_and_agent(target)
        info["java_package"] = java_pkg
        info["system_prompt_file"] = agent_file
        return info

    # No recognized build manifest found
    ignored_roots = {".git", ".agents", ".evoloop", ".DS_Store"}
    meaningful = [p for p in target.iterdir() if p.name not in ignored_roots] if target.is_dir() else []
    info["is_empty_project"] = len(meaningful) == 0
    if info["is_empty_project"]:
        info["suggested_skill"] = "evoloop-new"
    return info


def _render_content(
    text: str,
    *,
    domain: str,
    framework: str,
    java_package: str,
) -> str:
    pkg_path = java_package.replace(".", "/")
    return (
        text.replace("__DOMAIN__", domain)
        .replace("__DOMAIN_TITLE__", domain.replace("_", " ").title())
        .replace("__FRAMEWORK__", framework)
        .replace("__JAVA_PACKAGE__", java_package)
        .replace("__PACKAGE_PATH__", pkg_path)
    )


def _update_pyproject(pyproject_path: Path, *, dry_run: bool) -> list[str]:
    actions: list[str] = []
    if not pyproject_path.is_file():
        actions.append(f"SKIP: {pyproject_path} not found (create with `uv init` first).")
        return actions

    content = pyproject_path.read_text(encoding="utf-8")
    updated = content

    if "[dependency-groups]" not in updated:
        dep_lines = "\n".join(f'    "{dep}",' for dep in EVAL_DEPS)
        updated = updated.rstrip() + f"\n\n[dependency-groups]\neval = [\n{dep_lines}\n]\n"
        actions.append("UPDATE: Added [dependency-groups].eval to pyproject.toml")
    elif "eval =" not in updated:
        dep_lines = "\n".join(f'    "{dep}",' for dep in EVAL_DEPS)
        updated = updated.replace(
            "[dependency-groups]",
            f"[dependency-groups]\neval = [\n{dep_lines}\n]",
            1,
        )
        actions.append("UPDATE: Added eval group under [dependency-groups] in pyproject.toml")

    if "[tool.pytest.ini_options]" not in updated:
        py_paths = '["src", "."]' if (pyproject_path.parent / "src").is_dir() else '["."]'
        updated = (
            updated.rstrip()
            + f'\n\n[tool.pytest.ini_options]\npythonpath = {py_paths}\ntestpaths = ["tests"]\n'
            + 'asyncio_default_fixture_loop_scope = "function"\n'
        )
        actions.append("UPDATE: Added [tool.pytest.ini_options] to pyproject.toml")

    if updated != content and not dry_run:
        pyproject_path.write_text(updated, encoding="utf-8")

    return actions


def _persist_stack_config(
    target: Path,
    *,
    stack: str,
    domain: str,
    framework: str,
    build_tool: str,
    java_package: str,
    project_name: str | None = None,
    system_prompt_file: str | None = None,
    dry_run: bool,
) -> list[str]:
    """Create or update .evoloop/config.yaml with the selected stack, commands, and paths."""
    config_path = target / ".evoloop" / "config.yaml"
    defaults = STACK_DEFAULTS[stack]
    pkg_path = java_package.replace(".", "/")

    def _sub(v: str) -> str:
        return v.replace("__PACKAGE_PATH__", pkg_path).replace("__DOMAIN__", domain)

    if config_path.is_file():
        cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    else:
        cfg = {
            "version": 1,
            "budgets": {"max_system_prompt_words": 120, "default_max_tool_calls": 4},
            "evolve": {
                "execution_mode": "subagent",
                "max_iterations": 4,
                "run_judge": True,
                "require_approval_for_scenarios": True,
                "require_approval_for_evaluators": True,
                "stop_on_unrecovered_regression": True,
                "max_file_edits_same_failure": 3,
                "targeted_rerun_before_full": True,
            },
        }

    project = dict(cfg.get("project") or {})
    if project_name:
        project["name"] = project_name
    else:
        project.setdefault("name", target.name)
    project["stack"] = stack
    project["build_tool"] = build_tool
    project["framework"] = framework
    project["domain"] = domain
    project["report_format"] = defaults["report_format"]
    if stack == "java":
        project["java_package"] = java_package
    cfg["project"] = project

    paths = dict(cfg.get("paths") or {})
    paths["dataset"] = f"evals/datasets/{domain}_flows.yaml"
    paths.setdefault("evaluations_dir", "evaluations")
    for k, v in defaults["paths"].items():
        paths[k] = _sub(v)
    if system_prompt_file:
        paths["system_prompt_file"] = system_prompt_file
    if stack == "java" and build_tool == "gradle":
        paths["junit_reports_dir"] = "build/test-results/test"
    cfg["paths"] = paths

    commands = dict(defaults["commands"])
    if stack == "java" and build_tool == "gradle":
        commands = {
            "offline_test": "./gradlew test",
            "live_eval": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true",
            "live_eval_with_judge": "./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true -DrunJudge=true",
        }
    cfg["commands"] = commands

    gov = dict(cfg.get("governance") or {})
    for k, v_list in defaults["governance"].items():
        gov[k] = [_sub(item) for item in v_list]
    cfg["governance"] = gov

    if not dry_run:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    verb = "WOULD PERSIST" if dry_run else "PERSIST"
    return [f"{verb}: .evoloop/config.yaml (stack={stack}, build_tool={build_tool}, report_format={defaults['report_format']})"]


def scaffold_project(
    target: Path,
    *,
    stack: str = "python",
    domain: str = "domain",
    framework: str | None = None,
    build_tool: str | None = None,
    java_package: str = "com.example.agent",
    project_name: str | None = None,
    system_prompt_file: str | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> list[str]:
    """Copy common + stack-specific eval templates into an existing project and persist stack config."""
    if stack not in STACK_DEFAULTS:
        raise ValueError(f"Unsupported stack '{stack}'. Supported stacks: {sorted(STACK_DEFAULTS)}")

    detected = detect_project(target)
    resolved_framework = framework or STACK_DEFAULTS[stack]["framework"]
    resolved_build_tool = build_tool or STACK_DEFAULTS[stack]["build_tool"]
    resolved_project_name = project_name or (detected["project_name"] if detected["has_manifest"] else None)
    resolved_prompt_file = system_prompt_file or detected["system_prompt_file"]
    pkg_path = java_package.replace(".", "/")
    actions: list[str] = []

    if not detected["has_manifest"]:
        actions.append(
            "NOTE: No build manifest (pyproject.toml / pom.xml / build.gradle) found. "
            "If creating a new agent from scratch, use the `evoloop-new` skill."
        )

    for subdir in ("common", stack):
        src_root = TEMPLATES_DIR / subdir
        if not src_root.is_dir():
            continue
        for src in sorted(src_root.rglob("*")):
            if src.is_dir() or src.suffix in {".iml", ".pyc"} or src.name == ".DS_Store" or "__pycache__" in src.parts:
                continue
            rel = src.relative_to(src_root)
            if rel.name == "domain_flows.yaml":
                rel = rel.with_name(f"{domain}_flows.yaml")
            if stack == "python" and resolved_framework != "deepagents" and rel.name == "deepagents_adapter.py":
                continue

            rel_str = str(rel).replace("__PACKAGE_PATH__", pkg_path)
            dest = target / rel_str
            if dest.exists() and not force:
                actions.append(f"EXISTS (skipped): {rel_str}")
                continue

            rendered = _render_content(
                src.read_text(encoding="utf-8"),
                domain=domain,
                framework=resolved_framework,
                java_package=java_package,
            )
            if not dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(rendered, encoding="utf-8")
            actions.append(f"{'WOULD CREATE' if dry_run else 'CREATE'}: {rel_str}")

    if stack == "python":
        actions.extend(_update_pyproject(target / "pyproject.toml", dry_run=dry_run))
    elif stack == "java":
        actions.append(
            "NOTE (Java): Ensure test dependencies `org.junit.jupiter:junit-jupiter` (JUnit 5) and "
            "`org.yaml:snakeyaml` are declared in pom.xml / build.gradle."
        )

    actions.extend(
        _persist_stack_config(
            target,
            stack=stack,
            domain=domain,
            framework=resolved_framework,
            build_tool=resolved_build_tool,
            java_package=java_package,
            project_name=resolved_project_name,
            system_prompt_file=resolved_prompt_file,
            dry_run=dry_run,
        )
    )
    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold evoloop evaluation harness into an existing agent repository (brownfield)."
    )
    parser.add_argument("--target", type=Path, default=Path("."), help="Target project root directory.")
    parser.add_argument(
        "--detect",
        action="store_true",
        help="Inspect the target repository (read-only) and print detected stack metadata as JSON.",
    )
    parser.add_argument(
        "--stack",
        default=None,
        choices=sorted(STACK_DEFAULTS),
        help="Target language stack (auto-detected from build manifest when omitted).",
    )
    parser.add_argument("--domain", default="domain", help="Short snake_case domain name (e.g., billing, support).")
    parser.add_argument(
        "--framework",
        default=None,
        help="Agent framework adapter (e.g., deepagents, custom, spring-ai, langchain4j, micronaut).",
    )
    parser.add_argument("--build-tool", default=None, help="Build tool (python: uv; java: maven | gradle).")
    parser.add_argument("--java-package", default=None, help="Base Java package for --stack java.")
    parser.add_argument("--project-name", default=None, help="Override project.name persisted in .evoloop/config.yaml.")
    parser.add_argument(
        "--system-prompt-file",
        default=None,
        help="Relative path to the file containing the agent system prompt.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing scaffold files.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    args = parser.parse_args(argv)

    if not args.target.is_dir():
        print(f"ERROR: Target directory does not exist: {args.target}", file=sys.stderr)
        return 2

    resolved_target = args.target.resolve()
    detected = detect_project(resolved_target)

    if args.detect:
        print(json.dumps(detected, indent=2))
        return 0

    resolved_stack = args.stack or detected["stack"] or "python"
    resolved_build_tool = args.build_tool or (
        detected["build_tool"] if detected["stack"] == resolved_stack else None
    )
    resolved_framework = args.framework or (
        detected["framework"] if detected["stack"] == resolved_stack else None
    )
    resolved_java_package = args.java_package or detected["java_package"] or "com.example.agent"

    actions = scaffold_project(
        resolved_target,
        stack=resolved_stack,
        domain=args.domain,
        framework=resolved_framework,
        build_tool=resolved_build_tool,
        java_package=resolved_java_package,
        project_name=args.project_name,
        system_prompt_file=args.system_prompt_file,
        force=args.force,
        dry_run=args.dry_run,
    )
    for line in actions:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
