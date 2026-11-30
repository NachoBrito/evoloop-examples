#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Idempotently append or update an evaluation run row in evaluations/README.md."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TABLE_HEADER = """# Evaluation Reports

This table lists historical live evaluation runs.
Each row links to the analysis, progress comparison, task list, and raw output.

## Reports

| Timestamp | Git HEAD | Command or Mode | Result | Checks | Duration | Analysis | Progress | Tasks | Raw Output |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
"""


def build_row(
    *,
    timestamp: str,
    git_head: str,
    command: str,
    scenarios_passed: int,
    scenarios_total: int,
    checks_passed: int,
    checks_total: int,
    duration: str,
    has_progress: bool,
) -> str:
    sc_pct = round((scenarios_passed / scenarios_total) * 100) if scenarios_total else 0
    ch_pct = round((checks_passed / checks_total) * 100, 1) if checks_total else 0.0
    is_perfect = scenarios_total > 0 and scenarios_passed == scenarios_total and checks_passed == checks_total

    result_cell = f"**{scenarios_passed}/{scenarios_total} ({sc_pct}%)**" if is_perfect else f"{scenarios_passed}/{scenarios_total} ({sc_pct}%)"
    checks_cell = f"**{checks_passed}/{checks_total} ({ch_pct:.0f}%)**" if is_perfect else f"{checks_passed}/{checks_total} ({ch_pct:.1f}%)"
    dur_cell = f"**{duration}**" if is_perfect else duration
    progress_cell = f"[progress.md](./{timestamp}/progress.md)" if has_progress else "— (baseline)"

    return (
        f"| `{timestamp}` | `{git_head}` | `{command}` | {result_cell} | {checks_cell} | {dur_cell} "
        f"| [analysis.md](./{timestamp}/analysis.md) | {progress_cell} "
        f"| [tasks.md](./{timestamp}/tasks.md) | [report](./{timestamp}/report) |"
    )


def update_index(index_path: Path, timestamp: str, row: str) -> None:
    if not index_path.is_file():
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(TABLE_HEADER + row + "\n", encoding="utf-8")
        return

    lines = index_path.read_text(encoding="utf-8").splitlines()
    marker = f"| `{timestamp}` |"
    replaced = False
    for idx, line in enumerate(lines):
        if line.startswith(marker):
            lines[idx] = row
            replaced = True
            break

    if not replaced:
        lines.append(row)

    index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Update evaluations/README.md with a run row.")
    parser.add_argument("--index", type=Path, default=Path("evaluations/README.md"))
    parser.add_argument("--timestamp", required=True)
    parser.add_argument("--head", required=True, help="Short git HEAD SHA.")
    parser.add_argument("--command", required=True)
    parser.add_argument("--report-json", type=Path, required=True, help="Output JSON from parse_pytest_report.py.")
    parser.add_argument("--baseline", action="store_true", help="Mark Progress column as baseline.")
    args = parser.parse_args(argv)

    if not args.report_json.is_file():
        print(f"ERROR: Report JSON not found: {args.report_json}", file=sys.stderr)
        return 2

    data = json.loads(args.report_json.read_text(encoding="utf-8"))
    run_dir = args.index.parent / args.timestamp
    has_progress = (not args.baseline) and (run_dir / "progress.md").is_file()

    row = build_row(
        timestamp=args.timestamp,
        git_head=args.head,
        command=args.command,
        scenarios_passed=int(data["scenarios_passed"]),
        scenarios_total=int(data["scenarios_total"]),
        checks_passed=int(data["checks_passed"]),
        checks_total=int(data["checks_total"]),
        duration=str(data.get("duration_human", "—")),
        has_progress=has_progress,
    )
    update_index(args.index, args.timestamp, row)
    print(f"Updated {args.index} for {args.timestamp}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
