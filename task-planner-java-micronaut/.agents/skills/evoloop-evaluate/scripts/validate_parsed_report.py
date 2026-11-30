#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Validate a parsed.json evaluation report against the Evoloop parsed-report v1.0 contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "parsed_report.schema.json"

REQUIRED_TOP_LEVEL = {
    "schema_version",
    "stack",
    "report_format",
    "scenarios_passed",
    "scenarios_total",
    "scenario_pass_rate_pct",
    "checks_passed",
    "checks_total",
    "check_pass_rate_pct",
    "deterministic_checks_passed",
    "deterministic_checks_total",
    "judge_active",
    "duration_seconds",
    "duration_human",
    "evaluators",
    "judge_only_failures",
    "cases",
}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate_parsed_report(data: Any) -> list[str]:
    """Return a list of schema violation messages (empty if valid)."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Root must be a JSON object."]

    missing = sorted(REQUIRED_TOP_LEVEL - set(data.keys()))
    if missing:
        errors.append(f"Missing required top-level field(s): {missing}")

    extra = sorted(set(data.keys()) - REQUIRED_TOP_LEVEL)
    if extra:
        errors.append(f"Unexpected top-level field(s): {extra}")

    if data.get("schema_version") != "1.0":
        errors.append(f"schema_version must be '1.0', got {data.get('schema_version')!r}.")

    for str_field in ("stack", "report_format", "duration_human"):
        val = data.get(str_field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"'{str_field}' must be a non-empty string.")

    for int_field in (
        "scenarios_passed",
        "scenarios_total",
        "checks_passed",
        "checks_total",
        "deterministic_checks_passed",
        "deterministic_checks_total",
    ):
        val = data.get(int_field)
        if not _is_int(val) or val < 0:
            errors.append(f"'{int_field}' must be a non-negative integer, got {val!r}.")

    for pct_field in ("scenario_pass_rate_pct", "check_pass_rate_pct"):
        val = data.get(pct_field)
        if not _is_num(val) or not (0 <= float(val) <= 100):
            errors.append(f"'{pct_field}' must be a number in [0, 100], got {val!r}.")

    if not isinstance(data.get("judge_active"), bool):
        errors.append("'judge_active' must be a boolean.")

    dur = data.get("duration_seconds")
    if dur is not None and (not _is_num(dur) or float(dur) < 0):
        errors.append(f"'duration_seconds' must be a non-negative number or null, got {dur!r}.")

    evaluators = data.get("evaluators")
    if not isinstance(evaluators, dict):
        errors.append("'evaluators' must be an object.")
    else:
        for ev_name, ev_obj in evaluators.items():
            if not isinstance(ev_obj, dict):
                errors.append(f"evaluators.{ev_name} must be an object.")
                continue
            if ev_obj.get("type") not in ("deterministic", "llm_judge"):
                errors.append(f"evaluators.{ev_name}.type must be 'deterministic' or 'llm_judge'.")
            for f in ("passed", "total"):
                if not _is_int(ev_obj.get(f)) or ev_obj[f] < 0:
                    errors.append(f"evaluators.{ev_name}.{f} must be a non-negative integer.")
            if not _is_num(ev_obj.get("pass_rate_pct")):
                errors.append(f"evaluators.{ev_name}.pass_rate_pct must be a number.")
            fc = ev_obj.get("failed_cases")
            if not isinstance(fc, list) or not all(isinstance(x, str) for x in fc):
                errors.append(f"evaluators.{ev_name}.failed_cases must be a list of strings.")

    jof = data.get("judge_only_failures")
    if not isinstance(jof, list) or not all(isinstance(x, str) for x in jof):
        errors.append("'judge_only_failures' must be a list of strings.")

    cases = data.get("cases")
    if not isinstance(cases, list):
        errors.append("'cases' must be a list.")
    else:
        for idx, c in enumerate(cases):
            prefix = f"cases[{idx}]"
            if not isinstance(c, dict):
                errors.append(f"{prefix} must be an object.")
                continue
            if not isinstance(c.get("id"), str) or not c["id"]:
                errors.append(f"{prefix}.id must be a non-empty string.")
            if not isinstance(c.get("category"), str):
                errors.append(f"{prefix}.category must be a string.")
            if c.get("status") not in ("PASS", "FAIL"):
                errors.append(f"{prefix}.status must be 'PASS' or 'FAIL'.")
            for f in ("checks_passed", "checks_total"):
                if not _is_int(c.get(f)) or c[f] < 0:
                    errors.append(f"{prefix}.{f} must be a non-negative integer.")
            if not isinstance(c.get("failed_evaluators"), list):
                errors.append(f"{prefix}.failed_evaluators must be a list.")
            if not isinstance(c.get("failures"), list):
                errors.append(f"{prefix}.failures must be a list.")
            else:
                for f_idx, f_item in enumerate(c["failures"]):
                    if (
                        not isinstance(f_item, dict)
                        or not isinstance(f_item.get("evaluator"), str)
                        or not isinstance(f_item.get("reason"), str)
                    ):
                        errors.append(
                            f"{prefix}.failures[{f_idx}] must have string 'evaluator' and 'reason'."
                        )
            if c.get("final_response") is not None and not isinstance(c.get("final_response"), str):
                errors.append(f"{prefix}.final_response must be string or null.")
            if c.get("domain_tool_calls") is not None and not isinstance(c.get("domain_tool_calls"), str):
                errors.append(f"{prefix}.domain_tool_calls must be string or null.")
            if c.get("skill_loaded") is not None and not isinstance(c.get("skill_loaded"), bool):
                errors.append(f"{prefix}.skill_loaded must be boolean or null.")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate parsed.json against Evoloop schema.")
    parser.add_argument("parsed_json", type=Path, help="Path to parsed.json file.")
    args = parser.parse_args(argv)

    if not args.parsed_json.is_file():
        print(f"ERROR: File not found: {args.parsed_json}", file=sys.stderr)
        return 2

    data = json.loads(args.parsed_json.read_text(encoding="utf-8"))
    errors = validate_parsed_report(data)
    if errors:
        for e in errors:
            print(f"SCHEMA ERROR: {e}", file=sys.stderr)
        return 1
    print(f"OK: {args.parsed_json} conforms to {SCHEMA_PATH.name} (v1.0).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
