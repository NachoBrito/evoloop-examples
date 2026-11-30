---
name: evoloop-evolve
description: Orchestrate a bounded, safeguarded self-evolving optimization loop (`evaluate` → circuit breakers & approval gates → `implement` → re-`evaluate`) by dispatching each iteration to fresh subagents to avoid context-window rot.
---

# Evoloop Evolve

Orchestrate the iterative evaluation-driven improvement loop with **defense-in-depth** safeguards: constitutional budgets, protected-path lock, circuit breakers, mandatory human-approval pauses for Scenario and Evaluator changes, and fresh subagent dispatch per phase.

## Architecture: Subagent-Dispatched Coordinator Loop

To prevent context-window rot from raw pytest logs across multi-iteration runs, the coordinator **never reads raw `evaluations/<ts>/report` files directly** unless presenting an approval diff to the user. Instead:
- The coordinator tracks state via `scripts/evolve_state.py` (`.evoloop/.evolve-lock` and `.evoloop/.evolve-state.json`).
- Each **Evaluate** phase is dispatched to a fresh subagent (`evoloop-evaluate`) that returns only the timestamp, parsed metrics JSON path, and a 5-line summary.
- Each **Implement** phase is dispatched to a fresh subagent (`evoloop-implement`) that receives only `.evoloop/memory/constitution.md`, `.evoloop/config.yaml`, and `evaluations/<ts>/tasks.md`, applies safe sections, runs offline tests + `commit_section.py`, and returns the commit SHA(s).

## Writing Style Requirement

Read [`../evoloop-constitution/references/writing-guide.md`](../evoloop-constitution/references/writing-guide.md) (`.agents/skills/evoloop-constitution/references/writing-guide.md`) and enforce it throughout the loop:
- Follow `writing-guide.md` in every human-approval request, status report, and final summary produced by the coordinator.
- Explicitly instruct every dispatched Evaluate and Implement subagent to follow `.agents/skills/evoloop-constitution/references/writing-guide.md` in all generated documents (`analysis.md`, `progress.md`, `tasks.md`, `README.md`, `AGENTS.md`, `SKILL.md`) and in all added or edited code comments, docstrings, Javadocs, and YAML comments.

## Workflow

### Step 1: Initialize Evolve Session
1. Read `.evoloop/memory/constitution.md` and `.evoloop/config.yaml`.
2. Verify the working tree is clean (`git status --short`) and offline tests pass (`uv run pytest`).
3. Start the evolve session and activate `.evoloop/.evolve-lock`:
   ```bash
   uv run .agents/skills/evoloop-evolve/scripts/evolve_state.py start --config .evoloop/config.yaml
   ```

### Step 2: Iterative Loop (Bounded by `evolve.max_iterations`)
For each iteration `1 .. max_iterations`:

1. **Dispatch Evaluate Subagent:**
   Invoke a fresh subagent (`self` / coding subagent) with instructions to execute the `evoloop-evaluate` skill:
   - Run the configured live (+ judge) evaluation command, save raw output to `evaluations/<ts>/report`.
   - Parse the report with `parse_pytest_report.py --out evaluations/<ts>/parsed.json`.
   - Write `analysis.md`, `progress.md` (comparing against previous run), and `tasks.md`.
   - Update `evaluations/README.md`.
   - Return: `timestamp`, `git_head`, `evaluations/<ts>/parsed.json`, `evaluations/<ts>/tasks.md`, and a concise summary.

2. **Evaluate Circuit Breakers & Approval Gates:**
   Run `evolve_state.py record` deterministically:
   ```bash
   uv run .agents/skills/evoloop-evolve/scripts/evolve_state.py record \
     --config .evoloop/config.yaml \
     --timestamp <ts> \
     --head <git_head> \
     --report-json evaluations/<ts>/parsed.json \
     --tasks evaluations/<ts>/tasks.md
   ```
   Inspect the JSON `decision` returned by `evolve_state.py`:
   - **`GOAL_REACHED`**: Stop the lock (`evolve_state.py stop`) and present the final summary (100% pass rate achieved).
   - **`MAX_ITERATIONS_REACHED`**, **`UNRECOVERED_REGRESSION`**, or **`OSCILLATION_DETECTED`**: Stop the lock (`evolve_state.py stop`), report the exact trigger + best-so-far commit SHA (offering `git revert` if regressed), and halt for human review.
   - **`APPROVAL_REQUIRED_SCENARIO`** or **`APPROVAL_REQUIRED_EVALUATOR`**:
     - **Halt immediately** before editing any protected/evaluator path.
     - Present a structured approval request to the user containing:
       1. Which scenario(s) and evaluator(s) failed
       2. Objective evidence from `evaluations/<ts>/report` proving why it is a scenario or evaluator defect rather than an agent bug
       3. The exact proposed diff (and required offline unit test if touching `evals/evaluators/**`)
     - Only after explicit user approval, dispatch an Implement subagent with the corresponding `--allow-scenario-edits` / `--allow-evaluator-edits` flag.
   - **`CONTINUE`**:
     - If `advisories` includes `JUDGE_ONLY_AUDIT`, instruct the Implement subagent to audit the judge input formatter first rather than blindly mutating `system_prompt`.

3. **Dispatch Implement Subagent (Safe Code & Skill Sections):**
   Invoke a fresh subagent to execute `evoloop-implement` on `evaluations/<ts>/tasks.md`:
   - Apply only approved sections (Code Fixes outside `evals/evaluators/**`, and Skill/Memory Updates).
   - Respect `budgets.max_system_prompt_words` and refactor-over-append rules.
   - Commit each section atomically via `commit_section.py` (which enforces `check_scope.py` and `uv run pytest`).
   - Optionally run a targeted `-k <failing_case_id>` smoke check if `evolve.targeted_rerun_before_full: true` before returning to the coordinator for the next full evaluation cycle.
   - Return: list of edited files and commit SHAs (pass edited files to the next `evolve_state.py record --edited-files ...` call for thrash detection).

### Step 3: Clean Up
Always run `evolve_state.py stop` when the loop terminates (whether on success, circuit breaker, or user cancel) so `.evoloop/.evolve-lock` is removed.
