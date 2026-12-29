"""Kiem thu logging va loi DynamoDB (Week 4): log JSON, khong lo du lieu nhay cam."""
import json
import logging

import pytest
from botocore.exceptions import ClientError

B1 = "booking-1"
B1_START, B1_END = "2030-01-01T01:00:00Z", "2030-01-01T03:00:00Z"
B1_SLOTS = ["2030-01-01T01:00:00Z", "2030-01-01T02:00:00Z"]
SECRET_REASON = "Ly do rieng tu cua giang vien"


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)

    def events(self):
        return [json.loads(r.getMessage()) for r in self.records]

    def text(self):
        return "\n".join(r.getMessage() for r in self.records)


@pytest.fixture
def logs():
    handler = ListHandler()
    names = ("approval_handler", "booking_handler")
    for name in names:
        logging.getLogger(name).addHandler(handler)
    yield handler
    for name in names:
        logging.getLogger(name).removeHandler(handler)


class BrokenTable:
    """Bang DynamoDB gia luon loi (vd bi throttle)."""

    def get_item(self, **kwargs):
        raise ClientError({"Error": {"Code": "ProvisionedThroughputExceededException",
                                     "Message": "Rate exceeded"}}, "GetItem")


def test_decision_is_logged_without_reason_text(aws, approval, logs):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    res = approval.lambda_handler({"bookingId": B1, "action": "REJECT", "approverId": "L01",
                                   "reason": SECRET_REASON}, None)
    assert res["statusCode"] == 200
    names = [e["event"] for e in logs.events()]
    assert names == ["approval_requested", "booking_decided"]
    decided = logs.events()[-1]
    assert decided["bookingId"] == B1 and decided["status"] == "REJECTED" and decided["releasedSlots"] == 2
    assert SECRET_REASON not in logs.text()


def test_forbidden_is_logged_as_warning(aws, approval, logs):
    res = approval.lambda_handler({"bookingId": B1, "action": "APPROVE", "approverId": "S1"}, None)
    assert res["statusCode"] == 403
    assert logs.records[-1].levelno == logging.WARNING
    assert logs.events()[-1]["event"] == "forbidden"


def test_dynamodb_error_returns_500_and_logs_error_code(aws, approval, logs):
    approval.booking_table = BrokenTable()
    res = approval.lambda_handler({"bookingId": B1, "action": "APPROVE", "approverId": "L01"}, None)
    assert res["statusCode"] == 500
    assert res["message"] == "Internal server error"       # khong lo chi tiet loi ra ngoai
    last = logs.records[-1]
    assert last.levelno == logging.ERROR
    assert json.loads(last.getMessage()) == {"event": "unhandled_error",
                                             "errorType": "ProvisionedThroughputExceededException"}


def test_booking_creation_and_conflict_are_logged(aws, booking_module, logs):
    req = {"studentId": "S1", "resourceId": "LAB#LAB001",
           "startTime": "2030-01-01T08:00:00+07:00", "endTime": "2030-01-01T10:00:00+07:00"}
    assert booking_module.lambda_handler({"body": json.dumps(req)}, None)["statusCode"] == 201
    assert booking_module.lambda_handler({"body": json.dumps(req)}, None)["statusCode"] == 409
    events = logs.events()
    assert [e["event"] for e in events] == ["booking_created", "slot_conflict"]
    assert events[0]["slots"] == 2
    assert "S1" not in logs.text()  # khong ghi ma sinh vien vao log


def test_booking_dynamodb_error_returns_500(aws, booking_module, logs):
    booking_module.resources_table = BrokenTable()
    req = {"studentId": "S1", "resourceId": "LAB#LAB001",
           "startTime": "2030-01-01T08:00:00+07:00", "endTime": "2030-01-01T09:00:00+07:00"}
    res = booking_module.lambda_handler({"body": json.dumps(req)}, None)
    assert res["statusCode"] == 500
    assert logs.events()[-1] == {"event": "unhandled_error",
                                 "errorType": "ProvisionedThroughputExceededException"}
