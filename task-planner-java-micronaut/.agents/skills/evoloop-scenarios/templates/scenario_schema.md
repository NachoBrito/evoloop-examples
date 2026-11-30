# Evoloop Scenario YAML Schema

Store dataset files at `evals/datasets/<domain>_flows.yaml` with a top-level `cases:` list.

## Top-Level Structure

```yaml
cases:
  - id: <unique_snake_case_id>          # Required, unique across file
    description: <short summary>        # Required
    category: <category_name>           # Required (for example: happy_path, multi_turn, error_recovery, input_validation, edge_case, scope_adherence)
    turns:                              # Required, non-empty list of user messages
      - "User turn 1 message"
      - "User turn 2 follow-up"
    fake_client:                        # Optional fault-injection and fixture config
      fail_mode: service_outage         # Passed to build_fake_client(case)
    expected_tool_calls:                # Required (may be [] for zero-tool cases)
      - name: <domain_tool_name>
        args: { key: "value" }
    trajectory_match_mode: unordered    # Required: strict | unordered | subset | superset
    forbidden_tools:                    # Optional list of tool names forbidden across all turns
      - <domain_tool_name>
    turn_assertions:                    # Recommended for all multi-turn cases (len(turns) > 1)
      - turn_index: 0                   # 0-based index into turns
        forbidden_tools: [<tool>]
        required_tools: [<tool>]
    max_tool_calls: 4                   # Required non-negative integer
    allow_duplicate_calls: false        # Optional (default false)
    grounded_any_of:                    # Optional list of token groups (OR inside each group, AND across groups)
      - ["42.00", "$42", "$42.00"]      # Factual tokens only; avoid fragile prose synonym lists
      - ["ORD-1001"]
    forbidden_substrings:               # Optional substrings that must not appear in the final response
      - "EUR"
      - "internal_tool_name"
    rubric_criteria: >                  # Required clear, unambiguous rubric for LLM-as-a-Judge
      Clear description of required trajectory and response quality.
```

## Validation Rules in `validate_scenarios.py`

`validate_scenarios.py` checks these rules:

- `cases` must be a non-empty list.
- Every case must define a unique `id`, `description`, `category`, non-empty `turns`, `expected_tool_calls`, `trajectory_match_mode` (`strict`, `unordered`, `subset`, or `superset`), integer `max_tool_calls >= 0`, and non-empty `rubric_criteria`.
- `turn_assertions[].turn_index` must be in `[0, len(turns) - 1]`.
- If `--harness` exposes `DOMAIN_TOOLS`, every tool in `expected_tool_calls`, `forbidden_tools`, and `turn_assertions` must exist in `DOMAIN_TOOLS`.
- The validator warns if a multi-turn case (`len(turns) > 1`) omits `turn_assertions`.
- The validator warns if any `grounded_any_of` group has more than 4 entries, because large groups often indicate fragile synonym lists.
- The validator warns if the length of `expected_tool_calls` exceeds `max_tool_calls`.
