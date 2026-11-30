#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Deterministically parse a raw pytest agentic-flow report into structured JSON metrics."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

DETERMINISTIC_EVALUATORS = [
    "trajectory_match",
    "tool_policy",
    "efficiency_budget",
    "groundedness",
]
JUDGE_EVALUATORS = [
    "trajectory_quality",
    "response_quality",
]

COLLECTED_RE = re.compile(r"collected\s+(\d+)\s+items?")
DURATION_RE = re.compile(r"in\s+(\d+(?:\.\d+)?)s\s*(?:\([^)]+\))?\s*=+\s*$", re.MULTILINE)
FAILURE_HEADER_RE = re.compile(r"^_+\s+\S+\[([^\]]+)\]\s+_+$", re.MULTILINE)
SHORT_FAILED_RE = re.compile(r"^FAILED\s+\S+\[([^\]]+)\]", re.MULTILINE)
CHECK_FAILURE_RE = re.compile(r"^\s*E\s+-\s+\[([a-zA-Z0-9_]+)\]\s+(.+)$")
FINAL_RESP_RE = re.compile(r"^\s*E\s+Final response:\s*(.+)$")
TOOL_CALLS_RE = re.compile(r"^\s*E\s+Domain tool calls:\s*(.+)$")
SKILL_LOADED_RE = re.compile(r"^\s*E\s+Skill loaded \([^)]+\):\s*(True|False)$")
SUMMARY_COUNTS_RE = re.compile(r"(?:(\d+)\s+failed)?(?:,\s*)?(?:(\d+)\s+passed)?")


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    total = int(round(seconds))
    mins, secs = divmod(total, 60)
    if mins > 0:
        return f"{mins}m {secs:02d}s"
    return f"{secs}s"


def _load_case_order(dataset_path: Path | None) -> list[dict[str, str]]:
    if dataset_path is None or not dataset_path.is_file():
        return []
    data = yaml.safe_load(dataset_path.read_text(encoding="utf-8")) or {}
    return [
        {"id": c["id"], "category": str(c.get("category", "general"))}
        for c in data.get("cases", [])
        if isinstance(c, dict) and "id" in c
    ]


def parse_report(
    report_text: str,
    *,
    dataset_path: Path | None = None,
    with_judge: bool | None = None,
    stack: str = "python",
) -> dict[str, Any]:
    """Parse raw pytest output from tests/test_agentic_flows.py into structured metrics."""
    text = report_text.replace("\r\n", "\n").replace("\r", "\n")

    collected_match = COLLECTED_RE.search(text)
    collected = int(collected_match.group(1)) if collected_match else None

    duration_match = DURATION_RE.search(text)
    duration_seconds = float(duration_match.group(1)) if duration_match else None

    # Parse detailed failure blocks
    headers = list(FAILURE_HEADER_RE.finditer(text))
    failed_details: dict[str, dict[str, Any]] = {}
    for i, match in enumerate(headers):
        case_id = match.group(1)
        start = match.end()
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        block = text[start:end]
        # Stop before warnings or short test summary if this is the last failure block
        for sentinel in ("=== warnings summary ===", "=== short test summary info ==="):
            s_idx = block.find(sentinel)
            if s_idx != -1:
                block = block[:s_idx]

        failed_checks: list[dict[str, str]] = []
        final_response = None
        domain_tool_calls = None
        skill_loaded = None

        for line in block.splitlines():
            m_check = CHECK_FAILURE_RE.match(line)
            if m_check:
                failed_checks.append(
                    {"evaluator": m_check.group(1), "reason": m_check.group(2).strip()}
                )
                continue
            m_resp = FINAL_RESP_RE.match(line)
            if m_resp:
                final_response = m_resp.group(1).strip()
                continue
            m_tc = TOOL_CALLS_RE.match(line)
            if m_tc:
                domain_tool_calls = m_tc.group(1).strip()
                continue
            m_sk = SKILL_LOADED_RE.match(line)
            if m_sk:
                skill_loaded = m_sk.group(1) == "True"

        failed_details[case_id] = {
            "failed_evaluators": [c["evaluator"] for c in failed_checks],
            "failures": failed_checks,
            "final_response": final_response,
            "domain_tool_calls": domain_tool_calls,
            "skill_loaded": skill_loaded,
        }

    # Also capture any FAILED ids from short summary (e.g. non-assertion runtime errors)
    for m in SHORT_FAILED_RE.finditer(text):
        cid = m.group(1)
        if cid not in failed_details:
            failed_details[cid] = {
                "failed_evaluators": ["runtime_error"],
                "failures": [{"evaluator": "runtime_error", "reason": "Test errored without evaluator assertion."}],
                "final_response": None,
                "domain_tool_calls": None,
                "skill_loaded": None,
            }

    # Determine whether judge evaluators were active
    observed_evals = {
        ev for d in failed_details.values() for ev in d["failed_evaluators"]
    }
    if with_judge is None:
        judge_active = bool(observed_evals & set(JUDGE_EVALUATORS)) or "--run-judge" in text
    else:
        judge_active = with_judge

    active_evaluators = list(DETERMINISTIC_EVALUATORS) + (
        list(JUDGE_EVALUATORS) if judge_active else []
    )

    dataset_cases = _load_case_order(dataset_path)
    if dataset_cases and (collected is None or collected == len(dataset_cases)):
        case_entries = dataset_cases
    else:
        # Fallback if dataset not provided or targeted -k subset was run
        case_entries = [{"id": cid, "category": "unknown"} for cid in failed_details]

    scenarios_total = collected if collected is not None else len(case_entries)
    scenarios_failed = len(failed_details)
    scenarios_passed = max(scenarios_total - scenarios_failed, 0)

    checks_per_scenario = len(active_evaluators)
    checks_total = scenarios_total * checks_per_scenario
    total_failed_checks = sum(
        min(len(d["failed_evaluators"]), checks_per_scenario)
        for d in failed_details.values()
    )
    checks_passed = max(checks_total - total_failed_checks, 0)

    # Per-evaluator pass rates
    evaluator_stats: dict[str, dict[str, Any]] = {}
    for ev in active_evaluators:
        failed_for_ev = [
            cid for cid, d in failed_details.items() if ev in d["failed_evaluators"]
        ]
        ev_passed = max(scenarios_total - len(failed_for_ev), 0)
        evaluator_stats[ev] = {
            "type": "deterministic" if ev in DETERMINISTIC_EVALUATORS else "llm_judge",
            "passed": ev_passed,
            "total": scenarios_total,
            "pass_rate_pct": round((ev_passed / scenarios_total) * 100, 1) if scenarios_total else 0.0,
            "failed_cases": failed_for_ev,
        }

    # Per-case summary
    cases_summary: list[dict[str, Any]] = []
    judge_only_failures: list[str] = []
    for entry in case_entries:
        cid = entry["id"]
        if cid in failed_details:
            d = failed_details[cid]
            fevs = d["failed_evaluators"]
            det_failed = [e for e in fevs if e in DETERMINISTIC_EVALUATORS]
            judge_failed = [e for e in fevs if e in JUDGE_EVALUATORS]
            if not det_failed and judge_failed:
                judge_only_failures.append(cid)
            cases_summary.append(
                {
                    "id": cid,
                    "category": entry["category"],
                    "status": "FAIL",
                    "checks_passed": max(checks_per_scenario - len(fevs), 0),
                    "checks_total": checks_per_scenario,
                    **d,
                }
            )
        else:
            cases_summary.append(
                {
                    "id": cid,
                    "category": entry["category"],
                    "status": "PASS",
                    "checks_passed": checks_per_scenario,
                    "checks_total": checks_per_scenario,
                    "failed_evaluators": [],
                    "failures": [],
                    "final_response": None,
                    "domain_tool_calls": None,
                    "skill_loaded": None,
                }
            )

    det_total = scenarios_total * len(DETERMINISTIC_EVALUATORS)
    det_failed_count = sum(
        len([e for e in d["failed_evaluators"] if e in DETERMINISTIC_EVALUATORS])
        for d in failed_details.values()
    )
    det_passed = max(det_total - det_failed_count, 0)

    return {
        "schema_version": "1.0",
        "stack": stack,
        "report_format": "pytest",
        "scenarios_passed": scenarios_passed,
        "scenarios_total": scenarios_total,
        "scenario_pass_rate_pct": round((scenarios_passed / scenarios_total) * 100, 1) if scenarios_total else 0.0,
        "checks_passed": checks_passed,
        "checks_total": checks_total,
        "check_pass_rate_pct": round((checks_passed / checks_total) * 100, 1) if checks_total else 0.0,
        "deterministic_checks_passed": det_passed,
        "deterministic_checks_total": det_total,
        "judge_active": judge_active,
        "duration_seconds": duration_seconds,
        "duration_human": format_duration(duration_seconds),
        "evaluators": evaluator_stats,
        "judge_only_failures": judge_only_failures,
        "cases": cases_summary,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Parse raw pytest agentic-flow report to JSON.")
    parser.add_argument("report", type=Path, help="Path to raw pytest report file.")
    parser.add_argument("--dataset", type=Path, default=None, help="Optional YAML dataset path for full case list.")
    parser.add_argument("--with-judge", action="store_true", default=None, help="Force judge_active=True.")
    parser.add_argument("--no-judge", action="store_false", dest="with_judge", help="Force judge_active=False.")
    parser.add_argument("--out", type=Path, default=None, help="Optional file path to write JSON output.")
    args = parser.parse_args(argv)

    if not args.report.is_file():
        print(f"ERROR: Report file not found: {args.report}", file=sys.stderr)
        return 2

    parsed = parse_report(
        args.report.read_text(encoding="utf-8"),
        dataset_path=args.dataset,
        with_judge=args.with_judge,
    )
    rendered = json.dumps(parsed, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
