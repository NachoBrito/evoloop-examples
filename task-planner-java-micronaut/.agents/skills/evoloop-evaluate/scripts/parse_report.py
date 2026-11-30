#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Stack-aware report parser dispatcher: formats raw test output into schema-validated parsed.json (v1.0)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from parse_junit_report import _collect_xml_files, parse_junit_xml_strings  # noqa: E402
from parse_pytest_report import parse_report as parse_pytest_text  # noqa: E402
from validate_parsed_report import validate_parsed_report  # noqa: E402

STACK_DEFAULT_FORMAT = {
    "python": "pytest",
    "java": "junit-xml",
}


def resolve_stack_and_format(
    config_path: Path | None,
    stack_arg: str | None,
    format_arg: str | None,
) -> tuple[str, str]:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) if (config_path and config_path.is_file()) else {}
    proj = cfg.get("project") or {}
    stack = stack_arg or proj.get("stack") or "python"
    fmt = format_arg or proj.get("report_format") or STACK_DEFAULT_FORMAT.get(stack, "json")
    return str(stack), str(fmt)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Parse a native test report into schema-validated parsed.json (v1.0)."
    )
    parser.add_argument("report", type=Path, help="Raw report file (pytest stdout, JUnit XML file/dir, or native parsed.json).")
    parser.add_argument("--config", type=Path, default=Path(".evoloop/config.yaml"))
    parser.add_argument("--dataset", type=Path, default=None, help="Optional YAML dataset path.")
    parser.add_argument("--stack", default=None, help="Override project.stack from config.yaml.")
    parser.add_argument("--format", dest="report_format", choices=["pytest", "junit-xml", "json"], default=None)
    parser.add_argument("--with-judge", action="store_true", default=None)
    parser.add_argument("--no-judge", action="store_false", dest="with_judge")
    parser.add_argument("--out", type=Path, default=None, help="Write validated parsed.json to this path.")
    args = parser.parse_args(argv)

    if not args.report.exists():
        print(f"ERROR: Report path not found: {args.report}", file=sys.stderr)
        return 2

    stack, fmt = resolve_stack_and_format(args.config, args.stack, args.report_format)

    if fmt == "pytest":
        parsed = parse_pytest_text(
            args.report.read_text(encoding="utf-8"),
            dataset_path=args.dataset,
            with_judge=args.with_judge,
            stack=stack,
        )
    elif fmt == "junit-xml":
        xml_files = _collect_xml_files(args.report)
        if not xml_files:
            print(f"ERROR: No JUnit XML files found in {args.report}", file=sys.stderr)
            return 2
        parsed = parse_junit_xml_strings(
            [f.read_text(encoding="utf-8") for f in xml_files],
            dataset_path=args.dataset,
            with_judge=args.with_judge,
            stack=stack,
        )
    elif fmt == "json":
        parsed = json.loads(args.report.read_text(encoding="utf-8"))
    else:
        print(f"ERROR: Unsupported report format: {fmt}", file=sys.stderr)
        return 2

    errors = validate_parsed_report(parsed)
    if errors:
        for e in errors:
            print(f"SCHEMA ERROR: {e}", file=sys.stderr)
        return 1

    rendered = json.dumps(parsed, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
