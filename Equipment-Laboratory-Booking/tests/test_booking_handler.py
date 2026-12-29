"""Kiem thu booking_handler: dat lich, chong trung gio va validation (moto)."""
import json

import boto3
import pytest

DAY = "2030-01-01"  # ngay trong tuong lai, gio Viet Nam (+07:00)


def req(start_hour, hours, resource_id="LAB#LAB001", student_id="S1", day=DAY):
    return {
        "studentId": student_id,
        "resourceId": resource_id,
        "startTime": f"{day}T{start_hour:02d}:00:00+07:00",
        "endTime": f"{day}T{start_hour + hours:02d}:00:00+07:00",
    }


def post(module, payload):
    res = module.lambda_handler({"body": json.dumps(payload)}, None)
    return res["statusCode"], json.loads(res["body"])


def booking_count():
    return len(boto3.resource("dynamodb").Table("Bookings").scan()["Items"])


# ---------------------------------------------------------------- Dat lich hop le
def test_create_booking_reserves_slots(aws, booking_module):
    status, body = post(booking_module, req(8, 2))  # 08:00-10:00 VN = 01:00-03:00 UTC
    assert status == 201
    booking = body["booking"]
    assert booking["status"] == "PENDING"
    assert body["reservedSlots"] == ["2030-01-01T01:00:00Z", "2030-01-01T02:00:00Z"]
    assert aws.get_booking(booking["bookingId"])["status"] == "PENDING"
    assert aws.slot_owner("2030-01-01T01:00:00Z") == booking["bookingId"]
    assert aws.slot_owner("2030-01-01T02:00:00Z") == booking["bookingId"]


# ---------------------------------------------------------------- Hai booking trung gio
def test_same_window_conflicts_and_writes_nothing(aws, booking_module):
    assert post(booking_module, req(8, 2))[0] == 201
    status, body = post(booking_module, req(8, 2))
    assert status == 409
    assert body["message"] == "This time slot is already booked"
    assert booking_count() == 1  # transaction bi huy, khong ghi booking thu hai


def test_partial_overlap_is_atomic(aws, booking_module):
    status, first = post(booking_module, req(8, 2))      # giu 08:00 va 09:00
    assert status == 201
    status, _ = post(booking_module, req(9, 2))          # 09:00-11:00, trung slot 09:00
    assert status == 409
    assert booking_count() == 1
    # Slot 10:00 (03:00Z) khong duoc ghi le, vi ca transaction bi huy
    assert aws.slot_owner("2030-01-01T03:00:00Z") is None
    assert aws.slot_owner("2030-01-01T02:00:00Z") == first["booking"]["bookingId"]


def test_adjacent_window_is_allowed(aws, booking_module):
    assert post(booking_module, req(8, 2))[0] == 201
    assert post(booking_module, req(10, 1))[0] == 201    # 10:00-11:00 lien ke, khong trung
    assert booking_count() == 2


def test_same_window_on_another_resource_is_allowed(aws, booking_module):
    boto3.resource("dynamodb").Table("Resources").put_item(Item={
        "resourceId": "EQUIPMENT#EQ001", "resourceType": "EQUIPMENT", "status": "AVAILABLE"})
    assert post(booking_module, req(8, 2))[0] == 201
    assert post(booking_module, req(8, 2, resource_id="EQUIPMENT#EQ001"))[0] == 201


# ---------------------------------------------------------------- Tai nguyen
def test_resource_not_found(aws, booking_module):
    assert post(booking_module, req(8, 1, resource_id="LAB#NOPE"))[0] == 404


def test_resource_not_available(aws, booking_module):
    boto3.resource("dynamodb").Table("Resources").put_item(Item={
        "resourceId": "LAB#MAINT", "resourceType": "LAB", "status": "MAINTENANCE"})
    status, body = post(booking_module, req(8, 1, resource_id="LAB#MAINT"))
    assert status == 409
    assert body["message"] == "Resource is not available"
    assert booking_count() == 0


# ---------------------------------------------------------------- Request khong hop le
@pytest.mark.parametrize("payload", [
    {"resourceId": "LAB#LAB001", "startTime": f"{DAY}T08:00:00+07:00", "endTime": f"{DAY}T09:00:00+07:00"},  # thieu studentId
    {**req(8, 1), "startTime": "not-a-time"},                     # sai dinh dang thoi gian
    {**req(8, 1), "startTime": f"{DAY}T08:00:00", "endTime": f"{DAY}T09:00:00"},  # thieu mui gio
    {**req(8, 1), "endTime": f"{DAY}T08:00:00+07:00"},           # ket thuc = bat dau
    {**req(8, 1), "startTime": f"{DAY}T08:30:00+07:00"},         # khong tron gio
    req(8, 1, day="2020-01-01"),                                  # thoi gian trong qua khu
    req(6, 1),                                                    # truoc 07:00
    req(16, 2),                                                   # ket thuc sau 17:00
    req(8, 4),                                                    # qua 3 gio
])
def test_invalid_requests_return_400(aws, booking_module, payload):
    status, _ = post(booking_module, payload)
    assert status == 400
    assert booking_count() == 0


    

# ---------------------------------------------------------------- Security (Week 4)
@pytest.mark.parametrize("raw_body", ["{not json", "[]", "\"text\"", "123"])
def test_malformed_body_returns_400(aws, booking_module, raw_body):
    res = booking_module.lambda_handler({"body": raw_body}, None)
    assert res["statusCode"] == 400
    assert booking_count() == 0


@pytest.mark.parametrize("field", ["studentId", "resourceId"])
def test_non_string_ids_return_400(aws, booking_module, field):
    status, _ = post(booking_module, {**req(8, 1), field: 123})
    assert status == 400
    assert booking_count() == 0