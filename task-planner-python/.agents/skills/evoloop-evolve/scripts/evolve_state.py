#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""State machine and circuit-breaker controller for evoloop-evolve."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

ACTIVE_TASK_RE = re.compile(r"^\s*-\s+\[\s\]\s+(.+)$")
SECTION_HEADER_RE = re.compile(r"^##\s+(\d+)\.\s+(.+)$")


def inspect_tasks_markdown(tasks_text: str) -> dict[str, list[str]]:
    """Extract active (`- [ ]`) tasks grouped by section and detect evaluator-approval items."""
    sections: dict[str, list[str]] = {
        "code": [],
        "skill": [],
        "scenario": [],
        "evaluator_approval": [],
    }
    current = None
    for line in tasks_text.splitlines():
        m_sec = SECTION_HEADER_RE.match(line.strip())
        if m_sec:
            num = m_sec.group(1)
            title = m_sec.group(2).lower()
            if num == "1" or "code" in title:
                current = "code"
            elif num == "2" or "skill" in title or "memory" in title:
                current = "skill"
            elif num == "3" or "scenario" in title:
                current = "scenario"
            else:
                current = None
            continue

        m_task = ACTIVE_TASK_RE.match(line)
        if m_task and current is not None:
            task_body = m_task.group(1).strip()
            sections[current].append(task_body)
            lower = task_body.lower()
            if (
                "requires approval: evaluator" in lower
                or "evals/evaluators" in lower
                or "llm_judge.py" in lower
                or "deterministic.py" in lower
            ):
                sections["evaluator_approval"].append(task_body)

    return sections


def _detect_oscillation(history: list[dict[str, Any]]) -> list[str]:
    """Return case IDs that flipped PASS/FAIL 3 times across the last 4 runs."""
    if len(history) < 4:
        return []
    window = history[-4:]
    case_ids = {cid for run in window for cid in run.get("case_statuses", {})}
    oscillating: list[str] = []
    for cid in sorted(case_ids):
        seq = [run.get("case_statuses", {}).get(cid) for run in window]
        if seq in (
            ["PASS", "FAIL", "PASS", "FAIL"],
            ["FAIL", "PASS", "FAIL", "PASS"],
        ):
            oscillating.append(cid)
    return oscillating


def _detect_file_thrash(
    history: list[dict[str, Any]],
    max_edits: int,
) -> list[str]:
    """Detect if the same file was edited >= max_edits times while the same case kept failing."""
    counts: dict[tuple[str, str], int] = {}
    for run in history:
        failed_cases = [
            cid for cid, st in run.get("case_statuses", {}).items() if st == "FAIL"
        ]
        for fpath in run.get("edited_files", []):
            for cid in failed_cases:
                key = (fpath, cid)
                counts[key] = counts.get(key, 0) + 1
    return [
        f"{fpath} (edited {cnt}x while '{cid}' failed)"
        for (fpath, cid), cnt in sorted(counts.items())
        if cnt >= max_edits
    ]


def evaluate_state(
    state: dict[str, Any],
    *,
    report: dict[str, Any],
    tasks_info: dict[str, list[str]],
    timestamp: str,
    git_head: str,
    edited_files: list[str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Record an iteration and return (updated_state, decision_payload)."""
    cfg = state["config"]
    history: list[dict[str, Any]] = list(state.get("history", []))
    iteration = len(history) + 1

    sc_passed = int(report["scenarios_passed"])
    sc_total = int(report["scenarios_total"])
    ch_passed = int(report["checks_passed"])
    ch_total = int(report["checks_total"])
    case_statuses = {c["id"]: c["status"] for c in report.get("cases", [])}

    entry = {
        "iteration": iteration,
        "timestamp": timestamp,
        "git_head": git_head,
        "scenarios_passed": sc_passed,
        "scenarios_total": sc_total,
        "checks_passed": ch_passed,
        "checks_total": ch_total,
        "case_statuses": case_statuses,
        "edited_files": list(edited_files or []),
    }

    best = state.get("best")
    prev_regressed = bool(state.get("last_iteration_regressed", False))
    current_score = (sc_passed, ch_passed)

    regressed_now = False
    unrecovered_regression = False
    if best is None:
        best = {
            "scenarios_passed": sc_passed,
            "checks_passed": ch_passed,
            "git_head": git_head,
            "timestamp": timestamp,
            "iteration": iteration,
        }
    else:
        best_score = (int(best["scenarios_passed"]), int(best["checks_passed"]))
        if current_score >= best_score:
            best = {
                "scenarios_passed": sc_passed,
                "checks_passed": ch_passed,
                "git_head": git_head,
                "timestamp": timestamp,
                "iteration": iteration,
            }
            regressed_now = False
        else:
            regressed_now = True
            if prev_regressed and cfg.get("stop_on_unrecovered_regression", True):
                unrecovered_regression = True

    history.append(entry)
    oscillating_cases = _detect_oscillation(history)
    thrash_hits = _detect_file_thrash(
        history, int(cfg.get("max_file_edits_same_failure", 3))
    )

    advisories: list[str] = []
    if (
        int(report.get("deterministic_checks_passed", 0))
        == int(report.get("deterministic_checks_total", 0))
        and report.get("judge_only_failures")
    ):
        advisories.append("JUDGE_ONLY_AUDIT")

    decision = "CONTINUE"
    reasons: list[str] = []

    if sc_total > 0 and sc_passed == sc_total and ch_passed == ch_total:
        decision = "GOAL_REACHED"
        reasons.append(f"All {sc_passed}/{sc_total} scenarios and {ch_passed}/{ch_total} checks passed.")
    elif unrecovered_regression:
        decision = "UNRECOVERED_REGRESSION"
        reasons.append(
            f"Two consecutive iterations below best ({best['scenarios_passed']}/{sc_total}, "
            f"{best['checks_passed']}/{ch_total} at {best['git_head']})."
        )
    elif oscillating_cases or thrash_hits:
        decision = "OSCILLATION_DETECTED"
        if oscillating_cases:
            reasons.append(f"Oscillating scenario(s): {oscillating_cases}")
        if thrash_hits:
            reasons.append(f"Repeated edits without resolution: {thrash_hits}")
    elif iteration >= int(cfg.get("max_iterations", 4)):
        decision = "MAX_ITERATIONS_REACHED"
        reasons.append(f"Reached max_iterations={cfg.get('max_iterations', 4)}.")
    elif cfg.get("require_approval_for_scenarios", True) and tasks_info["scenario"]:
        decision = "APPROVAL_REQUIRED_SCENARIO"
        reasons.append(
            f"Section 3 (Scenario Updates) has {len(tasks_info['scenario'])} active task(s) requiring human approval."
        )
    elif cfg.get("require_approval_for_evaluators", True) and tasks_info["evaluator_approval"]:
        decision = "APPROVAL_REQUIRED_EVALUATOR"
        reasons.append(
            f"Evaluator/Judge changes detected ({len(tasks_info['evaluator_approval'])} task(s)) requiring human approval."
        )
    else:
        reasons.append("Safe to execute Code/Skill tasks and proceed to next iteration.")

    new_state = {
        **state,
        "best": best,
        "last_iteration_regressed": regressed_now,
        "history": history,
        "last_decision": decision,
    }
    payload = {
        "decision": decision,
        "iteration": iteration,
        "max_iterations": int(cfg.get("max_iterations", 4)),
        "reasons": reasons,
        "advisories": advisories,
        "best": best,
        "active_tasks": tasks_info,
    }
    return new_state, payload


def _state_paths(repo: Path) -> tuple[Path, Path]:
    base = repo / ".evoloop"
    return base / ".evolve-lock", base / ".evolve-state.json"


def _load_evolve_config(config_path: Path) -> dict[str, Any]:
    defaults = {
        "max_iterations": 4,
        "require_approval_for_scenarios": True,
        "require_approval_for_evaluators": True,
        "stop_on_unrecovered_regression": True,
        "max_file_edits_same_failure": 3,
    }
    if config_path.is_file():
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        defaults.update(raw.get("evolve") or raw.get("heal") or {})
    return defaults


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage evoloop-evolve lock and circuit-breaker state.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_start = sub.add_parser("start", help="Initialize evolve state and create .evolve-lock.")
    p_start.add_argument("--repo", type=Path, default=Path("."))
    p_start.add_argument("--config", type=Path, default=Path(".evoloop/config.yaml"))
    p_start.add_argument("--max-iterations", type=int, default=None)

    p_rec = sub.add_parser("record", help="Record an evaluation run and evaluate circuit breakers.")
    p_rec.add_argument("--repo", type=Path, default=Path("."))
    p_rec.add_argument("--config", type=Path, default=Path(".evoloop/config.yaml"))
    p_rec.add_argument("--timestamp", required=True)
    p_rec.add_argument("--head", required=True)
    p_rec.add_argument("--report-json", type=Path, required=True)
    p_rec.add_argument("--tasks", type=Path, required=True)
    p_rec.add_argument("--edited-files", nargs="*", default=[])

    p_status = sub.add_parser("status", help="Show current evolve state.")
    p_status.add_argument("--repo", type=Path, default=Path("."))

    p_stop = sub.add_parser("stop", help="Remove .evolve-lock and close evolve session.")
    p_stop.add_argument("--repo", type=Path, default=Path("."))

    args = parser.parse_args(argv)
    lock_path, state_path = _state_paths(args.repo)

    if args.cmd == "start":
        evolve_cfg = _load_evolve_config(args.config)
        if args.max_iterations is not None:
            evolve_cfg["max_iterations"] = args.max_iterations
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc).isoformat()
        lock_path.write_text(f"started_at={now}\n", encoding="utf-8")
        state = {
            "started_at": now,
            "config": evolve_cfg,
            "best": None,
            "last_iteration_regressed": False,
            "history": [],
            "last_decision": None,
        }
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "started", "lock": str(lock_path), "config": evolve_cfg}, indent=2))
        return 0

    if args.cmd == "record":
        if not state_path.is_file():
            print("ERROR: No active evolve state. Run `evolve_state.py start` first.", file=sys.stderr)
            return 2
        state = json.loads(state_path.read_text(encoding="utf-8"))
        report = json.loads(args.report_json.read_text(encoding="utf-8"))
        tasks_info = inspect_tasks_markdown(args.tasks.read_text(encoding="utf-8"))
        new_state, payload = evaluate_state(
            state,
            report=report,
            tasks_info=tasks_info,
            timestamp=args.timestamp,
            git_head=args.head,
            edited_files=args.edited_files,
        )
        state_path.write_text(json.dumps(new_state, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(payload, indent=2))
        return 0

    if args.cmd == "status":
        if not state_path.is_file():
            print(json.dumps({"active": lock_path.exists(), "state": None}, indent=2))
            return 0
        state = json.loads(state_path.read_text(encoding="utf-8"))
        print(json.dumps({"active": lock_path.exists(), "state": state}, indent=2))
        return 0

    if args.cmd == "stop":
        if lock_path.exists():
            lock_path.unlink()
        print(json.dumps({"status": "stopped", "lock_removed": True}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
