---
name: evoloop-scenarios
description: Author, refine, and validate YAML evaluation scenarios under `evals/datasets/`. Enforces factual grounding tokens, anti-hallucination forbidden substrings, per-turn assertions, and deterministic rubric criteria, then runs the schema validator.
---

# Evoloop Scenarios

Define expected agent behavior as standardized, validated YAML scenarios under `evals/datasets/`, keeping them aligned with `AGENTS.md` and `skills/**/SKILL.md` while obeying the engineering rules in `.evoloop/memory/constitution.md`.

## Authoring Rules (Grounded in Runs 1–10 Lessons)

Read `templates/scenario_schema.md` for the full YAML schema. Follow these rules strictly:

1. **Cover all core behavioral categories:**
   - `happy_path` (default behavior & tool pairing)
   - `unit_normalization` / `parameter_normalization`
   - `multi_entity` (batching multiple lookups without looping or hallucinating)
   - `input_validation` (vague/missing inputs → `expected_tool_calls: []`, `trajectory_match_mode: strict`, `max_tool_calls: 0`, `forbidden_tools`)
   - `multi_turn` (clarification & context-retention follow-ups using `turn_assertions`)
   - `error_recovery` (not-found + simulated outage via `fake_client.fail_mode`)
   - `edge_case` (unsupported parameters / boundary values)
   - `scope_adherence` (out-of-scope requests)
2. **No brittle synonym lists in `grounded_any_of`:**
   - Put only **objective factual tokens** (numbers, units, entity names, status keywords) in `grounded_any_of`.
   - Never put 5+ open-ended conversational synonyms (e.g., `["sorry", "unable", "cannot", "not found", "couldn't", "apologize"]`) into `grounded_any_of`—delegate phrasing quality to `rubric_criteria` and the LLM judge.
3. **Use `forbidden_substrings` for anti-hallucination:**
   - On error recovery or unsupported-parameter cases, explicitly forbid leaked units, fabricated values, or unrequested conversion formulas (e.g., `"$0.00"`, `"EUR"`, `"USD"`).
4. **Use `turn_assertions` for every multi-turn scenario:**
   - Constrain `turn_index: 0` and `turn_index: 1` with `forbidden_tools` and `required_tools` so premature tool calls or skipped follow-up calls are caught deterministically.
5. **Write deterministic `rubric_criteria`:**
   - Describe one clear expected behavior per scenario. Avoid contradictory or vague "either/or" rubrics.

## Writing Style Requirement

Before writing or editing scenarios or YAML comments, read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`). Apply its Simplified Technical English rules to every scenario `description`, `rubric_criteria`, YAML comment, and any accompanying scenario documentation.

## Workflow

1. Read `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, `AGENTS.md`, `skills/**/SKILL.md`, `evals/fakes.py`, and `evals/harness.py` (to inspect `DOMAIN_TOOLS` and supported `fake_client` modes).
2. Draft or update the YAML dataset at the path configured in `.evoloop/config.yaml` (`paths.dataset`).
   - **Important:** If `.evoloop/.evolve-lock` is active, DO NOT modify existing scenarios without explicit user approval!
3. Run the deterministic schema & anti-pattern validator:
   ```bash
   uv run .agents/skills/evoloop-scenarios/scripts/validate_scenarios.py \
     <dataset_path> \
     --config .evoloop/config.yaml \
     --harness evals/harness.py
   ```
4. Fix all reported errors (and address warnings about brittle synonym lists or missing `turn_assertions`), then re-run the validator and `uv run pytest` (offline tests) to verify `test_dataset_loads_all_cases` passes.
