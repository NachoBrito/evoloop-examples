#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Commit staged changes for a single evoloop task section with scope guard, offline test gate, and Eval trailer."""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

import yaml

# Import sibling check_scope helper
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_scope import _git_changed_files, check_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Atomic evoloop section commit with scope guard and Eval trailer.")
    parser.add_argument("--message", "-m", required=True, help="Commit subject line.")
    parser.add_argument("--eval-ref", required=True, help="Relative path to analysis.md, e.g. evaluations/<ts>/analysis.md.")
    parser.add_argument("--config", type=Path, default=Path(".evoloop/config.yaml"))
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--allow-scenario-edits", action="store_true")
    parser.add_argument("--allow-evaluator-edits", action="store_true")
    parser.add_argument("--skip-offline-tests", action="store_true", help="Skip offline pytest gate (use only when no code/tests changed).")
    args = parser.parse_args(argv)

    repo = args.repo.resolve()
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8")) if args.config.is_file() else {}
    evolve_lock = (repo / ".evoloop" / ".evolve-lock").exists()

    try:
        staged = _git_changed_files(repo, include_working_tree=False)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not staged:
        print("ERROR: No staged changes to commit. Stage the section's files first.", file=sys.stderr)
        return 1

    scope = check_scope(
        staged,
        config=cfg,
        evolve_lock_active=evolve_lock,
        allow_scenario_edits=args.allow_scenario_edits,
        allow_evaluator_edits=args.allow_evaluator_edits,
    )
    if not scope["allowed"]:
        for v in scope["violations"]:
            print(f"BLOCKED: {v}", file=sys.stderr)
        return 1

    if not args.skip_offline_tests:
        offline_cmd = ((cfg.get("commands") or {}).get("offline_test")) or "uv run pytest"
        print(f"Running offline test gate: {offline_cmd}")
        test_res = subprocess.run(shlex.split(offline_cmd), cwd=repo, check=False)
        if test_res.returncode != 0:
            print("BLOCKED: Offline test gate failed. Fix tests before committing.", file=sys.stderr)
            return 1

    trailer = f"Eval: {args.eval_ref}"
    commit_res = subprocess.run(
        ["git", "commit", "-m", args.message, "-m", trailer],
        cwd=repo,
        check=False,
    )
    return commit_res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
