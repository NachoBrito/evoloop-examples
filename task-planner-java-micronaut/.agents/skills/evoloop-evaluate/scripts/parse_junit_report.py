#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Deterministically parse JUnit XML reports (Java Maven Surefire / Gradle) into parsed.json (v1.0)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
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

CASE_ID_IN_BRACKETS_RE = re.compile(r"\[([^\]]+)\]")
CASE_ID_IN_FLOW_RE = re.compile(r"Flow\s+'([^']+)'\s+failed")
CHECK_FAILURE_RE = re.compile(r"^\s*-\s+\[([a-zA-Z0-9_]+)\]\s+(.+)$")
FINAL_RESP_RE = re.compile(r"^\s*Final response:\s*(.+)$")
TOOL_CALLS_RE = re.compile(r"^\s*Domain tool calls:\s*(.+)$")
SKILL_LOADED_RE = re.compile(r"^\s*Skill loaded \([^)]+\):\s*(true|false|True|False)$")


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


def _extract_case_id(testcase_name: str, failure_text: str) -> str:
    m_flow = CASE_ID_IN_FLOW_RE.search(failure_text)
    if m_flow:
        return m_flow.group(1)
    # JUnit 5 parameterized display names often look like "testAgenticFlow(Map)[1] case_id" or "testAgenticFlow[case_id]"
    m_br = CASE_ID_IN_BRACKETS_RE.search(testcase_name)
    if m_br:
        inner = m_br.group(1).strip()
        if not inner.isdigit():
            return inner
        # Check trailing text after "[1] "
        after = testcase_name[m_br.end():].strip(" :-")
        if after:
            return after
    return testcase_name.strip()


def _parse_failure_text(text: str) -> dict[str, Any]:
    failed_checks: list[dict[str, str]] = []
    final_response = None
    domain_tool_calls = None
    skill_loaded = None

    for line in text.splitlines():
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
            skill_loaded = m_sk.group(1).lower() == "true"

    if not failed_checks:
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "Test failed.")
        failed_checks.append({"evaluator": "runtime_error", "reason": first_line})

    return {
        "failed_evaluators": [c["evaluator"] for c in failed_checks],
        "failures": failed_checks,
        "final_response": final_response,
        "domain_tool_calls": domain_tool_calls,
        "skill_loaded": skill_loaded,
    }


def _collect_xml_files(report_path: Path) -> list[Path]:
    if report_path.is_dir():
        files = sorted(report_path.glob("TEST-*.xml"))
        return files if files else sorted(report_path.glob("*.xml"))
    return [report_path]


def parse_junit_xml_strings(
    xml_docs: list[str],
    *,
    dataset_path: Path | None = None,
    with_judge: bool | None = None,
    stack: str = "java",
) -> dict[str, Any]:
    """Parse one or more JUnit XML report documents into parsed.json v1.0."""
    total_duration = 0.0
    has_duration = False
    observed_cases: list[str] = []
    failed_details: dict[str, dict[str, Any]] = {}
    judge_marker_found = False

    for doc in xml_docs:
        root = ET.fromstring(doc)
        suites = [root] if root.tag == "testsuite" else list(root.findall(".//testsuite"))
        for suite in suites:
            for prop in suite.findall("./properties/property"):
                if (
                    prop.attrib.get("name") == "runJudge"
                    and prop.attrib.get("value", "").strip().lower() == "true"
                ):
                    judge_marker_found = True
            for out_el in suite.findall(".//system-out"):
                if out_el.text and "[evoloop] runJudge=true" in out_el.text:
                    judge_marker_found = True
            if suite.attrib.get("time") is not None:
                try:
                    total_duration += float(suite.attrib["time"])
                    has_duration = True
                except ValueError:
                    pass
            for tc in suite.findall("testcase"):
                if tc.find("skipped") is not None:
                    continue
                tc_name = tc.attrib.get("name", "")
                fail_el = tc.find("failure")
                err_el = tc.find("error")
                issue_el = fail_el if fail_el is not None else err_el

                if issue_el is not None:
                    combined = "\n".join(
                        part
                        for part in [issue_el.attrib.get("message", ""), issue_el.text or ""]
                        if part
                    )
                    cid = _extract_case_id(tc_name, combined)
                    observed_cases.append(cid)
                    failed_details[cid] = _parse_failure_text(combined)
                else:
                    cid = _extract_case_id(tc_name, "")
                    observed_cases.append(cid)

    observed_evals = {
        ev for d in failed_details.values() for ev in d["failed_evaluators"]
    }
    judge_active = (
        bool(observed_evals & set(JUDGE_EVALUATORS)) or judge_marker_found
        if with_judge is None
        else with_judge
    )
    active_evaluators = list(DETERMINISTIC_EVALUATORS) + (
        list(JUDGE_EVALUATORS) if judge_active else []
    )

    dataset_cases = _load_case_order(dataset_path)
    dataset_cats = {c["id"]: c["category"] for c in dataset_cases}

    if dataset_cases and (not observed_cases or len(observed_cases) == len(dataset_cases)):
        case_entries = dataset_cases
    else:
        case_entries = [
            {"id": cid, "category": dataset_cats.get(cid, "unknown")}
            for cid in observed_cases
        ]

    scenarios_total = len(observed_cases) if observed_cases else len(case_entries)
    scenarios_failed = len(failed_details)
    scenarios_passed = max(scenarios_total - scenarios_failed, 0)

    checks_per_scenario = len(active_evaluators)
    checks_total = scenarios_total * checks_per_scenario
    total_failed_checks = sum(
        min(len(d["failed_evaluators"]), checks_per_scenario)
        for d in failed_details.values()
    )
    checks_passed = max(checks_total - total_failed_checks, 0)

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
    duration_seconds = round(total_duration, 3) if has_duration else None

    return {
        "schema_version": "1.0",
        "stack": stack,
        "report_format": "junit-xml",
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
    parser = argparse.ArgumentParser(description="Parse JUnit XML report(s) to parsed.json (v1.0).")
    parser.add_argument("report", type=Path, help="Path to a JUnit XML file or directory of XML files.")
    parser.add_argument("--dataset", type=Path, default=None, help="Optional YAML dataset path.")
    parser.add_argument("--stack", default="java", help="Stack label to record (default: java).")
    parser.add_argument("--with-judge", action="store_true", default=None)
    parser.add_argument("--no-judge", action="store_false", dest="with_judge")
    parser.add_argument("--out", type=Path, default=None, help="Optional file path to write JSON output.")
    args = parser.parse_args(argv)

    if not args.report.exists():
        print(f"ERROR: Report path not found: {args.report}", file=sys.stderr)
        return 2

    xml_files = _collect_xml_files(args.report)
    if not xml_files:
        print(f"ERROR: No JUnit XML files found in {args.report}", file=sys.stderr)
        return 2

    parsed = parse_junit_xml_strings(
        [f.read_text(encoding="utf-8") for f in xml_files],
        dataset_path=args.dataset,
        with_judge=args.with_judge,
        stack=args.stack,
    )
    rendered = json.dumps(parsed, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
