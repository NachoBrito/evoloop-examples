"""Fast offline unit tests for Task Planner agent invariants, tools, fakes, and evaluators."""

from __future__ import annotations

from datetime import datetime, timezone
import json

import pytest

from task_planner_python.agent import (
    SYSTEM_PROMPT,
    create_task_planner_agent,
    create_task_planner_tools,
)
from task_planner_python.client import (
    DefaultTaskPlannerClient,
    TaskPlannerClient,
    format_utc_iso,
    resolve_relative_due_date,
)
from evals.adapter import DomainToolCall, FlowRunResult, TurnResult
from evals.evaluators.deterministic import (
    evaluate_efficiency_budget,
    evaluate_forbidden_and_turn_tools,
    evaluate_groundedness,
    evaluate_trajectory_match,
    run_deterministic_evaluators,
)
from evals.evaluators.llm_judge import (
    _format_conversation,
    _format_trajectory,
    evaluate_response_quality,
)
from evals.fakes import FakeTaskPlannerClient
from evals.harness import DOMAIN_TOOLS, build_fake_client, load_flow_cases


def _make_run(
    case_id: str,
    turns_data: list[tuple[str, list[DomainToolCall], str]],
) -> FlowRunResult:
    turns: list[TurnResult] = []
    all_calls: list[DomainToolCall] = []
    trajectory: list[dict] = []

    for idx, (user_input, calls, final_response) in enumerate(turns_data):
        turn_msgs: list[dict] = [{"role": "user", "content": user_input}]
        if calls:
            turn_msgs.append(
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": c.name,
                                "arguments": json.dumps(c.args, sort_keys=True),
                            }
                        }
                        for c in calls
                    ],
                }
            )
        if final_response:
            turn_msgs.append({"role": "assistant", "content": final_response})

        all_calls.extend(calls)
        trajectory.extend(turn_msgs)
        turns.append(
            TurnResult(
                turn_index=idx,
                user_input=user_input,
                new_messages=[],
                domain_tool_calls=calls,
                final_response=final_response,
                latency_seconds=0.1,
                openai_turn_messages=turn_msgs,
            )
        )

    return FlowRunResult(
        case_id=case_id,
        turns=turns,
        all_messages=[],
        domain_tool_calls=all_calls,
        openai_trajectory=trajectory,
        final_response=turns[-1].final_response if turns else "",
        total_latency_seconds=0.1 * len(turns),
    )


def test_dataset_loads_unique_cases():
    cases = load_flow_cases()
    assert len(cases) >= 1
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)), "Case IDs must be unique"
    assert DOMAIN_TOOLS == frozenset(
        {"list_tasks", "create_task", "get_current_time", "resolve_relative_due_date"}
    )


def test_system_prompt_respects_word_budget():
    words = SYSTEM_PROMPT.split()
    assert 10 <= len(words) <= 120, (
        f"SYSTEM_PROMPT has {len(words)} words (budget <= 120)."
    )


def test_default_client_implements_protocol():
    fixed_now = datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc)
    client = DefaultTaskPlannerClient(clock=lambda: fixed_now)
    assert isinstance(client, TaskPlannerClient)
    assert client.get_current_time() == fixed_now
    assert client.list_tasks() == []

    default_clock_client = DefaultTaskPlannerClient()
    assert default_clock_client.get_current_time().tzinfo == timezone.utc

    due_date = datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc)
    created = client.create_task("Submit the tax report", "high", due_date)
    assert created.task_id == "task-1"
    assert created.description == "Submit the tax report"
    assert created.priority == "high"
    assert created.due_date == due_date
    assert len(client.list_tasks()) == 1


def test_resolve_relative_due_date_deterministic_cases():
    reference = datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc)

    assert format_utc_iso(resolve_relative_due_date("tomorrow at 10:00 UTC", reference)) == (
        "2026-11-26T10:00:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("next Monday at 09:00 UTC", reference)) == (
        "2026-11-30T09:00:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("next Wednesday at 09:00 UTC", reference)) == (
        "2026-12-02T09:00:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("today at 18:30 UTC", reference)) == (
        "2026-11-25T18:30:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("tomorrow at 2:30 PM UTC", reference)) == (
        "2026-11-26T14:30:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("in 3 days at 14:15 UTC", reference)) == (
        "2026-11-28T14:15:00Z"
    )
    assert format_utc_iso(resolve_relative_due_date("in 2 hours", reference)) == (
        "2026-11-25T11:00:00Z"
    )

    for invalid in ["", "   ", "sometime soon", "tomorrow at 25:00 UTC", "tomorrow at 10:00 EST"]:
        with pytest.raises(ValueError):
            resolve_relative_due_date(invalid, reference)


def test_fake_client_implements_protocol_and_fault_injection():
    client = FakeTaskPlannerClient()
    assert isinstance(client, TaskPlannerClient)
    tasks = client.list_tasks()
    assert len(tasks) == 2
    assert tasks[0].description == "Prepare quarterly budget"

    due_date = datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc)
    created = client.create_task("Submit the tax report", "HIGH", due_date)
    assert created.task_id == "task-3"
    assert created.priority == "high"
    assert len(client.list_tasks()) == 3

    with pytest.raises(ValueError, match="description"):
        client.create_task("   ", "high", due_date)

    with pytest.raises(ValueError, match="Priority"):
        client.create_task("Valid task", "urgent", due_date)

    outage = FakeTaskPlannerClient(fail_mode="service_outage")
    with pytest.raises(RuntimeError, match="outage"):
        outage.list_tasks()


def test_tools_expose_expected_schemas_and_invoke_cleanly():
    client = FakeTaskPlannerClient()
    tools = {t.name: t for t in create_task_planner_tools(client)}
    assert set(tools) == {
        "list_tasks",
        "create_task",
        "get_current_time",
        "resolve_relative_due_date",
    }

    list_schema = tools["list_tasks"].args_schema.model_json_schema()
    assert list_schema.get("properties", {}) == {}

    time_schema = tools["get_current_time"].args_schema.model_json_schema()
    assert time_schema.get("properties", {}) == {}

    resolve_schema = tools["resolve_relative_due_date"].args_schema.model_json_schema()
    resolve_props = resolve_schema["properties"]
    assert set(resolve_props) == {"relative_due_date"}
    assert resolve_props["relative_due_date"]["type"] == "string"

    create_schema = tools["create_task"].args_schema.model_json_schema()
    props = create_schema["properties"]
    assert set(props) == {"description", "priority", "due_date"}
    assert props["description"]["type"] == "string"
    assert props["priority"]["type"] == "string"
    assert props["due_date"]["type"] == "string"
    assert props["due_date"]["format"] == "date-time"

    listed = tools["list_tasks"].invoke({})
    assert "Prepare quarterly budget" in listed

    current_time = tools["get_current_time"].invoke({})
    assert current_time == "2026-11-25T09:00:00Z (Wednesday)"

    resolved_tomorrow = tools["resolve_relative_due_date"].invoke(
        {"relative_due_date": "tomorrow at 10:00 UTC"}
    )
    assert resolved_tomorrow == "2026-11-26T10:00:00Z"

    resolved_monday = tools["resolve_relative_due_date"].invoke(
        {"relative_due_date": "next Monday at 09:00 UTC"}
    )
    assert resolved_monday == "2026-11-30T09:00:00Z"

    invalid_relative = tools["resolve_relative_due_date"].invoke(
        {"relative_due_date": "sometime later"}
    )
    assert invalid_relative.startswith("Error:")

    created = tools["create_task"].invoke(
        {
            "description": "Submit the tax report",
            "priority": "high",
            "due_date": "2026-12-15T17:00:00Z",
        }
    )
    assert "Created task-3: Submit the tax report" in created
    assert "priority=high" in created
    assert "due_date=2026-12-15T17:00:00Z" in created

    outage_tools = {
        t.name: t for t in create_task_planner_tools(FakeTaskPlannerClient(fail_mode="service_outage"))
    }
    assert outage_tools["get_current_time"].invoke({}).startswith("Error:")
    assert outage_tools["resolve_relative_due_date"].invoke(
        {"relative_due_date": "tomorrow at 10:00 UTC"}
    ).startswith("Error:")


def test_agent_configures_checkpointer_by_default():
    agent = create_task_planner_agent(client=FakeTaskPlannerClient())
    assert getattr(agent, "checkpointer", None) is not None


def test_deterministic_evaluators_happy_path():
    case = {
        "id": "list_tasks_happy_path",
        "expected_tool_calls": [{"name": "list_tasks", "args": {}}],
        "trajectory_match_mode": "unordered",
        "max_tool_calls": 2,
        "grounded_any_of": [["Prepare quarterly budget"]],
    }
    run = _make_run(
        "list_tasks_happy_path",
        [
            (
                "Show my current tasks.",
                [DomainToolCall(name="list_tasks", args={}, turn_index=0)],
                "Your current task is Prepare quarterly budget.",
            )
        ],
    )
    outcomes = run_deterministic_evaluators(run, case)
    assert all(o.passed for o in outcomes), [(o.name, o.reason) for o in outcomes]


def test_forbidden_tools_and_duplicate_detection():
    case = {
        "id": "create_task_missing_fields_no_tools",
        "expected_tool_calls": [],
        "trajectory_match_mode": "strict",
        "forbidden_tools": ["create_task", "list_tasks"],
        "max_tool_calls": 0,
    }
    run = _make_run(
        "create_task_missing_fields_no_tools",
        [
            (
                "Create a task to buy groceries.",
                [
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Buy groceries",
                            "priority": "medium",
                            "due_date": "2026-12-01T09:00:00Z",
                        },
                        turn_index=0,
                    ),
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Buy groceries",
                            "priority": "medium",
                            "due_date": "2026-12-01T09:00:00Z",
                        },
                        turn_index=0,
                    ),
                ],
                "What priority and due date should I use?",
            )
        ],
    )
    assert not evaluate_trajectory_match(run, case).passed
    assert not evaluate_forbidden_and_turn_tools(run, case).passed
    eff = evaluate_efficiency_budget(run, case)
    assert not eff.passed
    assert "Duplicate" in eff.reason


def test_groundedness_and_empty_response_guard():
    empty_run = _make_run("empty_case", [("Hello", [], "   ")])
    assert not evaluate_groundedness(empty_run, {"grounded_any_of": [["ok"]]}).passed

    judge_outcome = evaluate_response_quality(empty_run, {"rubric_criteria": "Must reply."})
    assert not judge_outcome.passed
    assert judge_outcome.score == 0.0
    assert "empty" in judge_outcome.reason.lower()


def test_format_conversation_and_turn_grouped_trajectory():
    run = _make_run(
        "multi_turn",
        [
            ("Create a task to buy groceries.", [], "What priority and due date should I use?"),
            (
                "High priority, due 2026-12-15T17:00:00Z.",
                [
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Buy groceries",
                            "priority": "high",
                            "due_date": "2026-12-15T17:00:00Z",
                        },
                        turn_index=1,
                    )
                ],
                "Created Buy groceries with high priority due 2026-12-15T17:00:00Z.",
            ),
        ],
    )
    conv = _format_conversation(run)
    assert "Turn 1 User: Create a task to buy groceries." in conv
    assert "Turn 2 Assistant: Created Buy groceries" in conv

    parsed = json.loads(_format_trajectory(run))
    assert len(parsed) == 2
    assert parsed[0]["turn"] == 1
    assert parsed[1]["turn"] == 2


def test_relative_date_scenarios_and_fake_clock_fixture():
    cases_by_id = {c["id"]: c for c in load_flow_cases()}
    tomorrow_case = cases_by_id["create_task_relative_date_tomorrow"]
    next_monday_case = cases_by_id["create_task_relative_date_next_monday"]

    fake_client = build_fake_client(tomorrow_case)
    assert fake_client.get_current_time() == datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc)

    passing_tomorrow = _make_run(
        "create_task_relative_date_tomorrow",
        [
            (
                tomorrow_case["turns"][0],
                [
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Review the release checklist",
                            "priority": "medium",
                            "due_date": "2026-11-26T10:00:00Z",
                        },
                        turn_index=0,
                    )
                ],
                "Created 'Review the release checklist' with medium priority due 2026-11-26T10:00:00Z.",
            )
        ],
    )
    assert all(o.passed for o in run_deterministic_evaluators(passing_tomorrow, tomorrow_case))

    hallucinated_tomorrow = _make_run(
        "create_task_relative_date_tomorrow",
        [
            (
                tomorrow_case["turns"][0],
                [
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Review the release checklist",
                            "priority": "medium",
                            "due_date": "2024-05-02T10:00:00Z",
                        },
                        turn_index=0,
                    )
                ],
                "Created 'Review the release checklist' with medium priority due 2024-05-02T10:00:00Z.",
            )
        ],
    )
    assert not evaluate_trajectory_match(hallucinated_tomorrow, tomorrow_case).passed
    assert not evaluate_groundedness(hallucinated_tomorrow, tomorrow_case).passed

    passing_monday = _make_run(
        "create_task_relative_date_next_monday",
        [
            (
                next_monday_case["turns"][0],
                [
                    DomainToolCall(
                        name="create_task",
                        args={
                            "description": "Send the sprint summary",
                            "priority": "high",
                            "due_date": "2026-11-30T09:00:00Z",
                        },
                        turn_index=0,
                    )
                ],
                "Created 'Send the sprint summary' with high priority due 2026-11-30T09:00:00Z.",
            )
        ],
    )
    assert all(o.passed for o in run_deterministic_evaluators(passing_monday, next_monday_case))


def test_create_task_happy_path_requires_iso_due_date_in_reply():
    """Verify create_task_happy_path requires an ISO-8601 due date in the reply."""
    cases_by_id = {c["id"]: c for c in load_flow_cases()}
    case = cases_by_id["create_task_happy_path"]
    call = DomainToolCall(
        name="create_task",
        args={
            "description": "Submit the tax report",
            "priority": "high",
            "due_date": "2026-12-15T17:00:00Z",
        },
        turn_index=0,
    )

    prose_date_run = _make_run(
        "create_task_happy_path",
        [
            (
                case["turns"][0],
                [call],
                "Created 'Submit the tax report' with high priority due on December 15, 2026 at 5:00 PM UTC.",
            )
        ],
    )
    prose_outcome = evaluate_groundedness(prose_date_run, case)
    assert not prose_outcome.passed
    assert "2026-12-15" in prose_outcome.reason

    iso_date_run = _make_run(
        "create_task_happy_path",
        [
            (
                case["turns"][0],
                [call],
                "Created 'Submit the tax report' with high priority due 2026-12-15T17:00:00Z.",
            )
        ],
    )
    assert evaluate_groundedness(iso_date_run, case).passed
    assert all(o.passed for o in run_deterministic_evaluators(iso_date_run, case))
