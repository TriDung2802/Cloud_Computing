"""Kiem thu approval_handler tren DynamoDB gia lap (moto)."""
import json

import pytest

B1 = "booking-1"
B2 = "booking-2"
# 08:00-10:00 gio VN = 01:00-03:00 UTC
B1_START, B1_END = "2030-01-01T01:00:00Z", "2030-01-01T03:00:00Z"
B1_SLOTS = ["2030-01-01T01:00:00Z", "2030-01-01T02:00:00Z"]


def call(module, payload):
    # Mac dinh nguoi duyet la giang vien L01 (co quyen); test nao can khac thi tu truyen approverId
    payload = {"approverId": "L01", **payload}
    return module.lambda_handler(payload, None)


# ---------------------------------------------------------------- Booking hop le
def test_approve_valid_booking(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)

    res = call(approval, {"bookingId": B1, "action": "APPROVE", "approverId": "L01"})

    assert res["statusCode"] == 200
    assert res["status"] == "APPROVED"
    item = aws.get_booking(B1)
    assert item["status"] == "APPROVED"
    assert item["decidedBy"] == "L01"
    assert "decidedAt" in item
    # Duyet thi slot van duoc giu
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [B1, B1]


def test_action_is_case_insensitive(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    res = call(approval, {"bookingId": B1, "action": "approve"})
    assert res["statusCode"] == 200
    assert aws.get_booking(B1)["status"] == "APPROVED"


# ---------------------------------------------------------------- Booking bi tu choi
def test_reject_releases_only_its_own_slots(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    # Booking khac, lien ke 10:00-11:00 VN, khong duoc bi dong vao
    aws.booking(B2, "2030-01-01T03:00:00Z", "2030-01-01T04:00:00Z", slots=["2030-01-01T03:00:00Z"])

    res = call(approval, {"bookingId": B1, "action": "REJECT", "reason": "Lab bao tri"})

    assert res["statusCode"] == 200
    assert res["status"] == "REJECTED"
    assert res["releasedSlots"] == B1_SLOTS
    item = aws.get_booking(B1)
    assert item["status"] == "REJECTED"
    assert item["decisionReason"] == "Lab bao tri"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [None, None]
    assert aws.slot_owner("2030-01-01T03:00:00Z") == B2
    assert aws.get_booking(B2)["status"] == "PENDING"


def test_reject_when_a_slot_is_already_missing(aws, approval):
    # Du lieu khong day du (mat 1 slot) van tu choi duoc, khong loi
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS[:1])
    res = call(approval, {"bookingId": B1, "action": "REJECT"})
    assert res["statusCode"] == 200
    assert aws.slot_owner(B1_SLOTS[0]) is None


def test_reject_is_atomic_when_slot_belongs_to_other_booking(aws, approval):
    # Slot 02:00 bi ghi de boi booking khac -> khong duoc xoa, booking giu PENDING
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS[:1])
    aws.slot(B1_SLOTS[1], B2)

    res = call(approval, {"bookingId": B1, "action": "REJECT"})

    assert res["statusCode"] == 409
    assert aws.get_booking(B1)["status"] == "PENDING"
    assert aws.slot_owner(B1_SLOTS[0]) == B1  # transaction bi huy ca goi
    assert aws.slot_owner(B1_SLOTS[1]) == B2


def test_rejected_slot_can_be_booked_again(aws, approval, booking_module):
    """End-to-end: tao bang booking_handler -> tu choi -> dat lai cung khung gio thanh cong."""
    req = {"studentId": "S1", "resourceId": "LAB#LAB001",
           "startTime": "2030-01-01T08:00:00+07:00", "endTime": "2030-01-01T10:00:00+07:00"}

    first = booking_module.lambda_handler({"body": json.dumps(req)}, None)
    assert first["statusCode"] == 201
    booking_id = json.loads(first["body"])["booking"]["bookingId"]

    again = booking_module.lambda_handler({"body": json.dumps(req)}, None)
    assert again["statusCode"] == 409  # dang bi giu

    assert call(approval, {"bookingId": booking_id, "action": "REJECT"})["statusCode"] == 200

    after = booking_module.lambda_handler({"body": json.dumps(req)}, None)
    assert after["statusCode"] == 201  # slot da duoc giai phong


# ---------------------------------------------------------------- Booking da xu ly truoc do
def test_approve_already_approved(aws, approval):
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    res = call(approval, {"bookingId": B1, "action": "APPROVE"})
    assert res["statusCode"] == 409
    assert res["status"] == "APPROVED"


def test_reject_already_approved_keeps_slots(aws, approval):
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    res = call(approval, {"bookingId": B1, "action": "REJECT"})
    assert res["statusCode"] == 409
    assert aws.get_booking(B1)["status"] == "APPROVED"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [B1, B1]


def test_second_decision_is_rejected(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    assert call(approval, {"bookingId": B1, "action": "REJECT"})["statusCode"] == 200
    res = call(approval, {"bookingId": B1, "action": "APPROVE"})
    assert res["statusCode"] == 409
    assert aws.get_booking(B1)["status"] == "REJECTED"


# ---------------------------------------------------------------- Input sai / khong ton tai
def test_booking_not_found(aws, approval):
    res = call(approval, {"bookingId": "no-such-id", "action": "APPROVE"})
    assert res["statusCode"] == 404


def test_invalid_inputs(aws, approval):
    bad_payloads = [
        {"action": "APPROVE"},                                  # thieu bookingId
        {"bookingId": "   ", "action": "APPROVE"},              # bookingId rong
        {"bookingId": B1},                                      # thieu action
        {"bookingId": B1, "action": "CANCEL"},                  # action sai
        {"bookingId": B1, "action": "APPROVE", "approverId": 5},
        {"bookingId": B1, "action": "REJECT", "reason": "x" * 501},
    ]
    for payload in bad_payloads:
        assert call(approval, payload)["statusCode"] == 400, payload


# ---------------------------------------------------------------- Goi qua API Gateway
def test_api_gateway_format(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    event = {"pathParameters": {"id": B1}, "body": json.dumps({"action": "REJECT", "approverId": "L01"})}

    res = approval.lambda_handler(event, None)

    assert res["statusCode"] == 200
    assert res["headers"]["Content-Type"] == "application/json"
    body = json.loads(res["body"])
    assert body["status"] == "REJECTED"


def test_api_gateway_invalid_json(aws, approval):
    res = approval.lambda_handler({"body": "{not json"}, None)
    assert res["statusCode"] == 400
    assert "not valid JSON" in json.loads(res["body"])["message"]


# ---------------------------------------------------------------- Phan quyen (Week 4)
def test_admin_can_approve(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    res = call(approval, {"bookingId": B1, "action": "APPROVE", "approverId": "A01"})
    assert res["statusCode"] == 200
    assert aws.get_booking(B1)["decidedBy"] == "A01"


def test_missing_approver_is_rejected(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    res = approval.lambda_handler({"bookingId": B1, "action": "APPROVE"}, None)
    assert res["statusCode"] == 400
    assert aws.get_booking(B1)["status"] == "PENDING"


def test_unauthorized_approvers_get_403_and_nothing_changes(aws, approval):
    aws.booking(B1, B1_START, B1_END, slots=B1_SLOTS)
    for approver in ("S1", "L02", "NO_SUCH_USER"):  # sinh vien, giang vien bi khoa, khong ton tai
        for action in ("APPROVE", "REJECT"):
            res = call(approval, {"bookingId": B1, "action": action, "approverId": approver})
            assert res["statusCode"] == 403, (approver, action)
    assert aws.get_booking(B1)["status"] == "PENDING"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [B1, B1]  # slot khong bi xoa


def test_unauthorized_check_happens_before_booking_lookup(aws, approval):
    # Nguoi khong co quyen nhan 403 ca khi booking khong ton tai (khong lo thong tin booking)
    res = call(approval, {"bookingId": "no-such-id", "action": "APPROVE", "approverId": "S1"})
    assert res["statusCode"] == 403

    

# ---------------------------------------------------------------- Conditional write (Week 4)
def test_conditional_write_blocks_late_approve(aws, approval):
    # Mo phong 2 nguoi duyet cung luc: nguoi kia da duyet xong truoc khi lenh ghi cua minh chay
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    with pytest.raises(approval.Conflict):
        approval.approve_booking(B1, "2030-01-01T00:00:00Z", "L01", None)
    assert aws.get_booking(B1)["status"] == "APPROVED"


def test_conditional_write_blocks_late_reject_and_keeps_slots(aws, approval):
    aws.booking(B1, B1_START, B1_END, status="APPROVED", slots=B1_SLOTS)
    booking = aws.get_booking(B1)
    booking["status"] = "PENDING"  # ban doc cu, truoc khi nguoi kia duyet
    with pytest.raises(approval.Conflict):
        approval.reject_booking(booking, "2030-01-01T00:00:00Z", "L01", None)
    assert aws.get_booking(B1)["status"] == "APPROVED"
    assert [aws.slot_owner(s) for s in B1_SLOTS] == [B1, B1]  # transaction huy, slot con nguyen