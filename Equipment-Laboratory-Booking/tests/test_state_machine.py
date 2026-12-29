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


def test_notify_states_publish_to_sns(definition):
    states = definition["States"]
    expected = {"NotifyApproved": ("Booking Approved", "BookingApproved"),
                "NotifyRejected": ("Booking Rejected", "BookingRejected")}
    for name, (subject, nxt) in expected.items():
        state = states[name]
        assert state["Resource"] == "arn:aws:states:::sns:publish"
        assert state["Parameters"]["TopicArn"].endswith(":BookingNotifications")
        assert state["Parameters"]["Subject"] == subject
        assert state["Next"] == nxt
        assert state["Catch"][0]["Next"] == "NotificationFailed"
    assert states["CheckApproveResult"]["Choices"][0]["Next"] == "NotifyApproved"
    assert states["CheckRejectResult"]["Choices"][0]["Next"] == "NotifyRejected"


def test_both_branches_invoke_approval_handler(definition):
    for name in ("ApproveBooking", "RejectBooking"):
        state = definition["States"][name]
        assert state["Resource"] == "arn:aws:states:::lambda:invoke"
        assert state["Parameters"]["FunctionName"] == "approval_handler"


# ---------------------------------------------------------------- Chay thu voi handler that (moto)
class FakeSNS:
    """Ghi lai cac email ma state machine publish."""

    def __init__(self, fail=False):
        self.messages = []
        self.fail = fail

    def __call__(self, params):
        if self.fail:
            raise RuntimeError("SNS.AuthorizationErrorException")
        self.messages.append(params)
        return {"MessageId": f"msg-{len(self.messages)}"}


def execute(definition, approval, workflow_input, sns=None):
    sns = sns if sns is not None else FakeSNS()
    workflow_input = {"approverId": "L01", **workflow_input}
    return run(definition, workflow_input,
               {"approval_handler": lambda payload: approval.lambda_handler(payload, None),
                "sns:publish": sns})


def test_approve_branch_success(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    sns = FakeSNS()
    result = execute(definition, approval, {"bookingId": B1, "action": "APPROVE", "approverId": "L01"}, sns)
    assert result["status"] == "SUCCEEDED"
    assert result["state"] == "BookingApproved"
    assert result["path"] == ["ValidateInput", "ApproveBooking", "CheckApproveResult",
                              "NotifyApproved", "BookingApproved"]
    assert aws.get_booking(B1)["status"] == "APPROVED"
    # Email duyet: dung subject, co bookingId, resource, khung gio va nguoi dat
    assert len(sns.messages) == 1
    email = sns.messages[0]
    assert email["Subject"] == "Booking Approved"
    for text in (B1, "LAB#LAB001", B1_START, B1_END, "S1", "APPROVED"):
        assert text in email["Message"]


def test_reject_branch_success(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    sns = FakeSNS()
    result = execute(definition, approval, {"bookingId": B1, "action": "REJECT", "reason": "Trung lich"}, sns)
    assert result["status"] == "SUCCEEDED"
    assert result["state"] == "BookingRejected"
    assert result["path"][-2:] == ["NotifyRejected", "BookingRejected"]
    assert aws.get_booking(B1)["status"] == "REJECTED"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [None, None]
    assert len(sns.messages) == 1
    assert sns.messages[0]["Subject"] == "Booking Rejected"
    assert "REJECTED" in sns.messages[0]["Message"]
    assert "released" in sns.messages[0]["Message"]


def test_already_processed_fails(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    sns = FakeSNS()
    result = execute(definition, approval, {"bookingId": B1, "action": "REJECT"}, sns)
    assert result["status"] == "FAILED"
    assert result["error"] == "AlreadyProcessed"
    assert sns.messages == []  # khong gui email khi khong co gi thay doi


def test_not_found_fails(definition, aws, approval):
    sns = FakeSNS()
    result = execute(definition, approval, {"bookingId": "no-such-id", "action": "APPROVE"}, sns)
    assert result["status"] == "FAILED"
    assert result["error"] == "BookingNotFound"
    assert sns.messages == []


def test_sns_failure_keeps_decision_and_fails_visibly(definition, aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    result = execute(definition, approval, {"bookingId": B1, "action": "APPROVE"}, FakeSNS(fail=True))
    assert result["status"] == "FAILED"
    assert result["error"] == "NotificationFailed"
    assert aws.get_booking(B1)["status"] == "APPROVED"  # quyet dinh van duoc luu


@pytest.mark.parametrize("workflow_input", [
    {"action": "APPROVE"},                    # thieu bookingId
    {"bookingId": B1},                        # thieu action
    {"bookingId": B1, "action": "CANCEL"},    # action sai
    {"bookingId": 123, "action": "APPROVE"},  # bookingId khong phai chuoi
    {"bookingId": B1, "action": "APPROVE", "approverId": 5},     # approverId khong phai chuoi
])
def test_invalid_input_fails_before_lambda(definition, workflow_input):
    calls = []
    workflow_input = {"approverId": "L01", **workflow_input}
    result = run(definition, workflow_input, {"approval_handler": lambda p: calls.append(p) or {}})
    assert result["status"] == "FAILED"
    assert result["error"] == "InvalidInput"
    assert calls == []  # khong goi Lambda


def test_lambda_crash_goes_to_handler_error(definition):
    def crash(_payload):
        raise RuntimeError("Lambda.Unknown")

    result = run(definition, {"bookingId": B1, "action": "APPROVE", "approverId": "L01"},
                 {"approval_handler": crash})
    assert result["status"] == "FAILED"
    assert result["error"] == "HandlerError"


def test_unexpected_status_goes_to_handler_error(definition):
    result = run(definition, {"bookingId": B1, "action": "REJECT", "approverId": "L01"},
                 {"approval_handler": lambda p: {"statusCode": 500, "message": "Internal server error"}})
    assert result["error"] == "HandlerError"


# ---------------------------------------------------------------- Phan quyen (Week 4)
def test_missing_approver_fails_before_lambda(definition):
    calls = []
    result = run(definition, {"bookingId": B1, "action": "APPROVE"},
                 {"approval_handler": lambda p: calls.append(p) or {}})
    assert result["error"] == "InvalidInput"
    assert calls == []


@pytest.mark.parametrize("action", ["APPROVE", "REJECT"])
def test_unauthorized_approver_goes_to_not_authorized(definition, aws, approval, action):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    sns = FakeSNS()
    result = execute(definition, approval, {"bookingId": B1, "action": action, "approverId": "S1"}, sns)
    assert result["status"] == "FAILED"
    assert result["error"] == "NotAuthorized"
    assert sns.messages == []                          # khong gui email
    assert aws.get_booking(B1)["status"] == "PENDING"  # booking khong doi


def test_sample_inputs_are_valid_json():
    samples = sorted((STATE_MACHINE.parent / "samples").glob("*.json"))
    assert samples, "step-functions/samples/ is empty"
    for path in samples:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        assert "bookingId" in data and "action" in data, path.name