---
name: evoloop-evaluate
description: Run native live agentic flow evaluations (Python/pytest, Java/JUnit, or custom JSON), capture raw output to `evaluations/<timestamp>/report`, format & validate `parsed.json` against `schemas/parsed_report.schema.json`, and generate `analysis.md`, `progress.md`, `tasks.md`, and an updated `evaluations/README.md` row.
---

# Evoloop Evaluate

Execute the configured native evaluation suite, preserve unmodified raw output, produce a **schema-validated `evaluations/<ts>/parsed.json`** conforming to [`schemas/parsed_report.schema.json`](./schemas/parsed_report.schema.json) (v1.0), and generate structured triage artifacts under `evaluations/<YYYY-MM-DD_HH-MM-SS>/`.

## The `parsed.json` Contract (v1.0)

All downstream tools (`update_eval_index.py`, `evolve_state.py`, and report templates) consume `evaluations/<ts>/parsed.json` validated against `schemas/parsed_report.schema.json`. Never invent ad-hoc JSON keys or hand-count metrics — always generate and validate `parsed.json` via `scripts/parse_report.py`.

## Writing Style Requirement

Before generating evaluation reports or editing formatter code, read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`). Apply its Simplified Technical English rules to every generated report (`evaluations/<ts>/analysis.md`, `evaluations/<ts>/progress.md`, `evaluations/<ts>/tasks.md`, `evaluations/README.md`) and to any code comments or docstrings in custom report formatters.

## Workflow

### Step 1: Run the Native Evaluation Suite & Capture Raw Output
1. Read `.evoloop/config.yaml` (`project.stack`, `project.report_format`, `commands.*`, `paths.*`) and `.evoloop/memory/constitution.md`.
2. Create a timestamped directory `evaluations/<YYYY-MM-DD_HH-MM-SS>/`.
3. Run the configured live evaluation command and save raw output:
   - **Python (`report_format: pytest`):**
     ```bash
     TS=$(date +%Y-%m-%d_%H-%M-%S)
     mkdir -p "evaluations/$TS"
     uv run pytest tests/test_agentic_flows.py --run-live-agent --run-judge 2>&1 | tee "evaluations/$TS/report"
     ```
   - **Java (`report_format: junit-xml`):**
     ```bash
     TS=$(date +%Y-%m-%d_%H-%M-%S)
     mkdir -p "evaluations/$TS"
     mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true 2>&1 | tee "evaluations/$TS/report"
     # (or ./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true)
     ```
     Copy the generated JUnit XML report(s) from `paths.junit_reports_dir` (e.g., `target/surefire-reports/TEST-*AgenticFlowEvalTest.xml` or `build/test-results/test/TEST-*.xml`) into `evaluations/$TS/junit.xml`.
4. Record current `git rev-parse --short HEAD` and `git log -1 --pretty=%s`.

### Step 2: Format & Schema-Validate `parsed.json`
Run the stack-aware dispatcher `parse_report.py`, which reads `project.stack` and `project.report_format` from `.evoloop/config.yaml`, invokes the matching formatter (`parse_pytest_report.py`, `parse_junit_report.py`, or native `json`), and **validates the output against `schemas/parsed_report.schema.json`**:

```bash
# Python (pytest):
uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
  "evaluations/$TS/report" \
  --config .evoloop/config.yaml \
  --dataset <dataset_path_from_config> \
  --with-judge \
  --out "evaluations/$TS/parsed.json"

# Java (junit-xml):
uv run .agents/skills/evoloop-evaluate/scripts/parse_report.py \
  "evaluations/$TS/junit.xml" \
  --config .evoloop/config.yaml \
  --dataset <dataset_path_from_config> \
  --out "evaluations/$TS/parsed.json"
```

If `parse_report.py` exits non-zero with `SCHEMA ERROR`, fix the formatter or native output before continuing.

### Step 3: Write `evaluations/<ts>/analysis.md`
Follow `templates/analysis.md`:
1. Populate all metrics and tables directly from `evaluations/<ts>/parsed.json`.
2. Triage **every** failure into exactly one of the **4 root-cause buckets**:
   - **Code / Harness / Agent Runtime Bug**
   - **Evaluator / Judge Bug** *(audit this first whenever `judge_only_failures` is non-empty)*
   - **Skill / Agent Memory Gap** *(check `skill_loaded` before relying on `SKILL.md`-only edits)*
   - **Scenario Definition Issue**

### Step 4: Write `evaluations/<ts>/progress.md` (if a previous run exists)
Follow `templates/progress.md`: diff metrics and scenario outcomes against the prior run and grade each commit since the previous `HEAD`.

### Step 5: Write `evaluations/<ts>/tasks.md`
Follow `templates/tasks.md` with the 3 strict sections (**Code Fixes**, **Skill and Agent Memory Updates**, **Scenario Updates**), citing the applicable constitutional process principles and tagging any evaluator edits `[REQUIRES APPROVAL: EVALUATOR]`.

### Step 6: Update `evaluations/README.md`
```bash
uv run .agents/skills/evoloop-evaluate/scripts/update_eval_index.py \
  --index evaluations/README.md \
  --timestamp "$TS" \
  --head "$(git rev-parse --short HEAD)" \
  --command "<exact command run>" \
  --report-json "evaluations/$TS/parsed.json"
```
