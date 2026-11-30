"""Fast offline unit tests for the evaluation harness, fakes, and evaluators."""

from __future__ import annotations

import json

import pytest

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
from evals.fakes import FakeDomainClient
from evals.harness import load_flow_cases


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


def test_fake_client_happy_and_outage():
    client = FakeDomainClient()
    assert client.example_lookup("item-1")["status"] == "ok"

    outage = FakeDomainClient(fail_mode="service_outage")
    with pytest.raises(RuntimeError, match="outage"):
        outage.example_lookup("item-1")


def test_deterministic_evaluators_happy_path():
    case = {
        "id": "happy_path_example",
        "expected_tool_calls": [{"name": "example_tool", "args": {"query": "item-1"}}],
        "trajectory_match_mode": "unordered",
        "max_tool_calls": 2,
        "grounded_any_of": [["item-1"]],
    }
    run = _make_run(
        "happy_path_example",
        [
            (
                "Run an example lookup for item-1.",
                [DomainToolCall(name="example_tool", args={"query": "item-1"}, turn_index=0)],
                "Status for item-1 is ok.",
            )
        ],
    )
    outcomes = run_deterministic_evaluators(run, case)
    assert all(o.passed for o in outcomes), [(o.name, o.reason) for o in outcomes]


def test_forbidden_tools_and_duplicate_detection():
    case = {
        "id": "vague_input_no_tools",
        "expected_tool_calls": [],
        "trajectory_match_mode": "strict",
        "forbidden_tools": ["example_tool"],
        "max_tool_calls": 0,
    }
    run = _make_run(
        "vague_input_no_tools",
        [
            (
                "Check that thing.",
                [
                    DomainToolCall(name="example_tool", args={"query": "x"}, turn_index=0),
                    DomainToolCall(name="example_tool", args={"query": "x"}, turn_index=0),
                ],
                "Which item?",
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
            ("First turn", [], "Please clarify."),
            (
                "Second turn",
                [DomainToolCall(name="example_tool", args={"query": "item-1"}, turn_index=1)],
                "Item-1 is ok.",
            ),
        ],
    )
    conv = _format_conversation(run)
    assert "Turn 1 User: First turn" in conv
    assert "Turn 2 Assistant: Item-1 is ok." in conv

    parsed = json.loads(_format_trajectory(run))
    assert len(parsed) == 2
    assert parsed[0]["turn"] == 1
    assert parsed[1]["turn"] == 2
