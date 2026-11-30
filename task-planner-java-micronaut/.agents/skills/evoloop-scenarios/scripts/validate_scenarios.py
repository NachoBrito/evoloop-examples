#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0"]
# ///
"""Validate an evoloop YAML scenario dataset against schema and best-practice rules."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

VALID_MATCH_MODES = frozenset({"strict", "unordered", "subset", "superset"})
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
MAX_GROUNDED_GROUP_SIZE_WARN = 4


def extract_domain_tools_from_harness(harness_path: Path) -> set[str] | None:
    """Best-effort AST extraction of DOMAIN_TOOLS string literals from harness.py."""
    if not harness_path.is_file():
        return None
    tree = ast.parse(harness_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        target_name = None
        value_node = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            if isinstance(node.targets[0], ast.Name):
                target_name = node.targets[0].id
                value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value

        if target_name == "DOMAIN_TOOLS" and value_node is not None:
            tools = _extract_string_collection(value_node)
            if tools is not None:
                return tools
    return None


def _extract_string_collection(node: ast.AST) -> set[str] | None:
    if isinstance(node, (ast.Set, ast.List, ast.Tuple)):
        if all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts):
            return {e.value for e in node.elts}  # type: ignore[union-attr]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in ("frozenset", "set") and len(node.args) == 1:
            return _extract_string_collection(node.args[0])
    return None


def validate_dataset(
    data: Any,
    *,
    domain_tools: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a parsed YAML scenario dataset."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        return (["Top-level YAML must be a mapping containing a 'cases' list."], [])

    cases = data["cases"]
    if not cases:
        return (["'cases' list must not be empty."], [])

    seen_ids: set[str] = set()

    for idx, case in enumerate(cases):
        prefix = f"cases[{idx}]"
        if not isinstance(case, dict):
            errors.append(f"{prefix}: case must be a mapping.")
            continue

        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            errors.append(f"{prefix}: missing non-empty string 'id'.")
            label = prefix
        else:
            label = f"case '{case_id}'"
            if case_id in seen_ids:
                errors.append(f"{label}: duplicate case id.")
            seen_ids.add(case_id)
            if not ID_PATTERN.match(case_id):
                warnings.append(f"{label}: id should be lowercase snake_case.")

        for req_str in ("description", "category", "rubric_criteria"):
            val = case.get(req_str)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{label}: missing non-empty string '{req_str}'.")

        turns = case.get("turns")
        if not isinstance(turns, list) or not turns or not all(
            isinstance(t, str) and t.strip() for t in turns
        ):
            errors.append(f"{label}: 'turns' must be a non-empty list of non-empty strings.")
            num_turns = 0
        else:
            num_turns = len(turns)

        mode = case.get("trajectory_match_mode")
        if mode not in VALID_MATCH_MODES:
            errors.append(
                f"{label}: 'trajectory_match_mode' must be one of {sorted(VALID_MATCH_MODES)}, got {mode!r}."
            )

        expected = case.get("expected_tool_calls")
        if not isinstance(expected, list):
            errors.append(f"{label}: 'expected_tool_calls' must be a list (may be empty).")
            expected_count = 0
        else:
            expected_count = len(expected)
            for tc_idx, tc in enumerate(expected):
                if not isinstance(tc, dict) or not isinstance(tc.get("name"), str) or not tc["name"]:
                    errors.append(f"{label}: expected_tool_calls[{tc_idx}] must have a string 'name'.")
                    continue
                if "args" in tc and not isinstance(tc["args"], dict):
                    errors.append(f"{label}: expected_tool_calls[{tc_idx}].args must be a mapping.")
                if domain_tools is not None and tc["name"] not in domain_tools:
                    errors.append(
                        f"{label}: expected tool '{tc['name']}' is not in DOMAIN_TOOLS {sorted(domain_tools)}."
                    )

        max_calls = case.get("max_tool_calls")
        if not isinstance(max_calls, int) or isinstance(max_calls, bool) or max_calls < 0:
            errors.append(f"{label}: 'max_tool_calls' must be a non-negative integer.")
        elif expected_count > max_calls:
            warnings.append(
                f"{label}: expected_tool_calls ({expected_count}) exceeds max_tool_calls ({max_calls})."
            )

        forbidden_tools = case.get("forbidden_tools")
        if forbidden_tools is not None:
            if not isinstance(forbidden_tools, list) or not all(isinstance(t, str) for t in forbidden_tools):
                errors.append(f"{label}: 'forbidden_tools' must be a list of tool name strings.")
            elif domain_tools is not None:
                for t in forbidden_tools:
                    if t not in domain_tools:
                        errors.append(
                            f"{label}: forbidden tool '{t}' is not in DOMAIN_TOOLS {sorted(domain_tools)}."
                        )

        turn_assertions = case.get("turn_assertions")
        if num_turns > 1 and not turn_assertions:
            warnings.append(
                f"{label}: multi-turn case ({num_turns} turns) has no 'turn_assertions'."
            )
        if turn_assertions is not None:
            if not isinstance(turn_assertions, list):
                errors.append(f"{label}: 'turn_assertions' must be a list.")
            else:
                for ta_idx, ta in enumerate(turn_assertions):
                    if not isinstance(ta, dict):
                        errors.append(f"{label}: turn_assertions[{ta_idx}] must be a mapping.")
                        continue
                    t_idx = ta.get("turn_index")
                    if not isinstance(t_idx, int) or isinstance(t_idx, bool) or not (0 <= t_idx < num_turns):
                        errors.append(
                            f"{label}: turn_assertions[{ta_idx}].turn_index={t_idx!r} out of range [0, {max(num_turns - 1, 0)}]."
                        )
                    for field_name in ("forbidden_tools", "required_tools"):
                        tlist = ta.get(field_name)
                        if tlist is not None:
                            if not isinstance(tlist, list) or not all(isinstance(t, str) for t in tlist):
                                errors.append(f"{label}: turn_assertions[{ta_idx}].{field_name} must be a list of strings.")
                            elif domain_tools is not None:
                                for t in tlist:
                                    if t not in domain_tools:
                                        errors.append(
                                            f"{label}: turn_assertions[{ta_idx}].{field_name} references unknown tool '{t}'."
                                        )

        grounded = case.get("grounded_any_of")
        if grounded is not None:
            if not isinstance(grounded, list):
                errors.append(f"{label}: 'grounded_any_of' must be a list of token lists.")
            else:
                for g_idx, group in enumerate(grounded):
                    if not isinstance(group, list) or not group or not all(
                        isinstance(tok, str) and tok for tok in group
                    ):
                        errors.append(
                            f"{label}: grounded_any_of[{g_idx}] must be a non-empty list of non-empty strings."
                        )
                    elif len(group) > MAX_GROUNDED_GROUP_SIZE_WARN:
                        warnings.append(
                            f"{label}: grounded_any_of[{g_idx}] has {len(group)} tokens {group!r}; "
                            "avoid brittle conversational synonym lists (keep factual tokens only and use rubric_criteria for phrasing)."
                        )

        forbidden_substrings = case.get("forbidden_substrings")
        if forbidden_substrings is not None:
            if not isinstance(forbidden_substrings, list) or not all(
                isinstance(s, str) and s for s in forbidden_substrings
            ):
                errors.append(f"{label}: 'forbidden_substrings' must be a list of non-empty strings.")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate evoloop scenario YAML dataset.")
    parser.add_argument("dataset", type=Path, help="Path to scenario YAML file.")
    parser.add_argument("--harness", type=Path, default=None, help="Optional path to harness.py to check DOMAIN_TOOLS.")
    parser.add_argument("--config", type=Path, default=None, help="Optional path to .evoloop/config.yaml.")
    parser.add_argument("--strict-warnings", action="store_true", help="Exit non-zero on warnings as well as errors.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.dataset.is_file():
        print(f"ERROR: Dataset file not found: {args.dataset}", file=sys.stderr)
        return 2

    harness_path = args.harness
    if harness_path is None and args.config is not None and args.config.is_file():
        cfg = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
        h_str = (cfg.get("paths") or {}).get("harness")
        if h_str:
            harness_path = Path(h_str)

    domain_tools = extract_domain_tools_from_harness(harness_path) if harness_path else None
    data = yaml.safe_load(args.dataset.read_text(encoding="utf-8"))
    errors, warnings = validate_dataset(data, domain_tools=domain_tools)

    if args.as_json:
        print(
            json.dumps(
                {
                    "dataset": str(args.dataset),
                    "valid": len(errors) == 0 and (not args.strict_warnings or len(warnings) == 0),
                    "case_count": len(data.get("cases", [])) if isinstance(data, dict) else 0,
                    "domain_tools_checked": sorted(domain_tools) if domain_tools is not None else None,
                    "errors": errors,
                    "warnings": warnings,
                },
                indent=2,
            )
        )
    else:
        for w in warnings:
            print(f"WARN: {w}")
        for e in errors:
            print(f"ERROR: {e}")
        if not errors and not warnings:
            count = len(data.get("cases", [])) if isinstance(data, dict) else 0
            print(f"OK: {args.dataset} ({count} cases validated cleanly).")

    if errors or (args.strict_warnings and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
