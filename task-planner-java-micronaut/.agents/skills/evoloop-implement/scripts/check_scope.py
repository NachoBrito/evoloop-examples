#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Deterministic scope guard preventing unauthorized edits to protected or evaluator paths."""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PROTECTED = [
    ".evoloop/memory/constitution.md",
    ".evoloop/config.yaml",
    "evals/datasets/**",
    "tests/test_agentic_flows.py",
]
DEFAULT_EVALUATORS = ["evals/evaluators/**"]


def _matches_any(rel_path: str, patterns: list[str]) -> bool:
    normalized = rel_path.replace("\\", "/").lstrip("./")
    for pat in patterns:
        pat_norm = pat.replace("\\", "/").lstrip("./")
        if fnmatch.fnmatch(normalized, pat_norm):
            return True
        if pat_norm.endswith("/**"):
            prefix = pat_norm[:-3].rstrip("/")
            if normalized == prefix or normalized.startswith(prefix + "/"):
                return True
    return False


def _git_changed_files(repo_root: Path, *, include_working_tree: bool) -> list[str]:
    cmd = ["git", "diff", "--cached", "--name-only"]
    res = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"git diff failed: {res.stderr.strip()}")
    files = [line.strip() for line in res.stdout.splitlines() if line.strip()]

    if include_working_tree:
        res_wt = subprocess.run(
            ["git", "diff", "--name-only"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if res_wt.returncode == 0:
            for line in res_wt.stdout.splitlines():
                line = line.strip()
                if line and line not in files:
                    files.append(line)
    return files


def check_scope(
    changed_files: list[str],
    *,
    config: dict[str, Any] | None = None,
    evolve_lock_active: bool = False,
    allow_scenario_edits: bool = False,
    allow_evaluator_edits: bool = False,
) -> dict[str, Any]:
    """Validate changed file paths against protected_paths and evaluator_paths."""
    cfg = config or {}
    gov = cfg.get("governance") or {}
    evolve_cfg = cfg.get("evolve") or cfg.get("heal") or {}

    protected_patterns = list(gov.get("protected_paths") or DEFAULT_PROTECTED)
    evaluator_patterns = list(gov.get("evaluator_paths") or DEFAULT_EVALUATORS)

    require_scenario_approval = bool(evolve_cfg.get("require_approval_for_scenarios", True))
    require_evaluator_approval = bool(evolve_cfg.get("require_approval_for_evaluators", True))

    blocked_scenarios: list[str] = []
    blocked_evaluators: list[str] = []

    for f in changed_files:
        if _matches_any(f, protected_patterns):
            if (require_scenario_approval or evolve_lock_active) and not allow_scenario_edits:
                blocked_scenarios.append(f)
        if _matches_any(f, evaluator_patterns):
            if (require_evaluator_approval or evolve_lock_active) and not allow_evaluator_edits:
                blocked_evaluators.append(f)

    violations: list[str] = []
    if blocked_scenarios:
        violations.append(
            f"Protected scenario/test path(s) modified without --allow-scenario-edits: {blocked_scenarios}"
        )
    if blocked_evaluators:
        violations.append(
            f"Evaluator/judge path(s) modified without --allow-evaluator-edits: {blocked_evaluators}"
        )

    return {
        "allowed": len(violations) == 0,
        "evolve_lock_active": evolve_lock_active,
        "changed_files": changed_files,
        "blocked_scenarios": blocked_scenarios,
        "blocked_evaluators": blocked_evaluators,
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check staged/modified files against evoloop scope rules.")
    parser.add_argument("--config", type=Path, default=Path(".evoloop/config.yaml"))
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--files", nargs="*", default=None, help="Explicit file list (skips git diff).")
    parser.add_argument("--include-working-tree", action="store_true", help="Also inspect unstaged git changes.")
    parser.add_argument("--allow-scenario-edits", action="store_true", help="Permit protected_paths edits after explicit user approval.")
    parser.add_argument("--allow-evaluator-edits", action="store_true", help="Permit evaluator_paths edits after explicit user approval.")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8")) if args.config.is_file() else {}
    evolve_lock = (args.repo / ".evoloop" / ".evolve-lock").exists()

    if args.files is not None:
        changed = list(args.files)
    else:
        try:
            changed = _git_changed_files(args.repo, include_working_tree=args.include_working_tree)
        except RuntimeError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

    result = check_scope(
        changed,
        config=cfg,
        evolve_lock_active=evolve_lock,
        allow_scenario_edits=args.allow_scenario_edits,
        allow_evaluator_edits=args.allow_evaluator_edits,
    )

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        if result["allowed"]:
            print(f"OK: Scope check passed ({len(changed)} file(s)).")
        else:
            for v in result["violations"]:
                print(f"BLOCKED: {v}", file=sys.stderr)

    return 0 if result["allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
