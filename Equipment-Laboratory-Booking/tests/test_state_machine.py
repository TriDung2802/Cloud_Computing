"""Kiem thu step-functions/approval-workflow.json: cau truc + chay thu cac nhanh."""
import json
from pathlib import Path

import pytest

from asl_simulator import run

STATE_MACHINE = Path(__file__).resolve().parents[1] / "step-functions" / "approval-workflow.json"

B1 = "booking-1"
B1_START, B1_END = "2030-01-01T01:00:00Z", "2030-01-01T03:00:00Z"
B1_SLOTS = ["2030-01-01T01:00:00Z", "2030-01-01T02:00:00Z"]


@pytest.fixture(scope="module")
def definition():
    with open(STATE_MACHINE, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- Cau truc
def test_definition_structure(definition):
    states = definition["States"]
    assert definition["StartAt"] in states

    targets = set()
    for name, state in states.items():
        kind = state["Type"]
        if kind in ("Succeed", "Fail"):
            assert "Next" not in state, name
            continue
        if kind == "Choice":
            targets.update(c["Next"] for c in state["Choices"])
            assert "Default" in state, f"{name} needs a Default"
            targets.add(state["Default"])
        else:
            assert "Next" in state or state.get("End") is True, name
            if "Next" in state:
                targets.add(state["Next"])
            targets.update(c["Next"] for c in state.get("Catch", []))

    missing = targets - set(states)
    assert not missing, f"Next points to unknown states: {missing}"
    unreachable = set(states) - targets - {definition["StartAt"]}
    assert not unreachable, f"Unreachable states: {unreachable}"


def test_both_branches_invoke_approval_handler(definition):
    for name in ("ApproveBooking", "RejectBooking"):
        state = definition["States"][name]
        assert state["Resource"] == "arn:aws:states:::lambda:invoke"
        assert state["Parameters"]["FunctionName"] == "approval_handler"


# ---------------------------------------------------------------- Chay thu voi handler that (moto)
def execute(definition, approval, workflow_input):
    return run(definition, workflow_input,
               {"approval_handler": lambda payload: approval.lambda_handler(payload, None)})


def test_approve_branch_success(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    result = execute(definition, approval, {"bookingId": B1, "action": "APPROVE", "approverId": "L01"})
    assert result["status"] == "SUCCEEDED"
    assert result["state"] == "BookingApproved"
    assert result["path"] == ["ValidateInput", "ApproveBooking", "CheckApproveResult", "BookingApproved"]
    assert aws.get_booking(B1)["status"] == "APPROVED"


def test_reject_branch_success(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    result = execute(definition, approval, {"bookingId": B1, "action": "REJECT", "reason": "Trung lich"})
    assert result["status"] == "SUCCEEDED"
    assert result["state"] == "BookingRejected"
    assert aws.get_booking(B1)["status"] == "REJECTED"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [None, None]


def test_already_processed_fails(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    result = execute(definition, approval, {"bookingId": B1, "action": "REJECT"})
    assert result["status"] == "FAILED"
    assert result["error"] == "AlreadyProcessed"


def test_not_found_fails(definition, aws, approval):
    result = execute(definition, approval, {"bookingId": "no-such-id", "action": "APPROVE"})
    assert result["status"] == "FAILED"
    assert result["error"] == "BookingNotFound"


@pytest.mark.parametrize("workflow_input", [
    {"action": "APPROVE"},                    # thieu bookingId
    {"bookingId": B1},                        # thieu action
    {"bookingId": B1, "action": "CANCEL"},    # action sai
    {"bookingId": 123, "action": "APPROVE"},  # bookingId khong phai chuoi
])
def test_invalid_input_fails_before_lambda(definition, workflow_input):
    calls = []
    result = run(definition, workflow_input, {"approval_handler": lambda p: calls.append(p) or {}})
    assert result["status"] == "FAILED"
    assert result["error"] == "InvalidInput"
    assert calls == []  # khong goi Lambda


def test_lambda_crash_goes_to_handler_error(definition):
    def crash(_payload):
        raise RuntimeError("Lambda.Unknown")

    result = run(definition, {"bookingId": B1, "action": "APPROVE"}, {"approval_handler": crash})
    assert result["status"] == "FAILED"
    assert result["error"] == "HandlerError"


def test_unexpected_status_goes_to_handler_error(definition):
    result = run(definition, {"bookingId": B1, "action": "REJECT"},
                 {"approval_handler": lambda p: {"statusCode": 500, "message": "Internal server error"}})
    assert result["error"] == "HandlerError"
