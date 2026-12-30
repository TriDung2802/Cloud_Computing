"""
Fixtures dung chung: DynamoDB gia lap bang moto (khong goi AWS that).

Chay:  python -m pytest tests -v
"""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

# Thong tin AWS gia: phai dat TRUOC khi import boto3 / handler
os.environ.update({
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
    "AWS_SESSION_TOKEN": "testing",
    "AWS_DEFAULT_REGION": "us-east-1",
    "AWS_REGION": "us-east-1",
    "USERS_TABLE": "Users",
    "RESOURCES_TABLE": "Resources",
    "BOOKINGS_TABLE": "Bookings",
    "BOOKING_SLOTS_TABLE": "BookingSlots",
})
os.environ.pop("AWS_PROFILE", None)

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APPROVAL_HANDLER = ROOT / "backend" / "approval_handler" / "lambda_function.py"
BOOKING_HANDLER = ROOT / "backend" / "booking_handler" / "lambda_function.py"
STATE_MACHINE = ROOT / "step-functions" / "approval-workflow.json"

RESOURCE_ID = "LAB#LAB001"


def load_module(path, name):
    """Import lambda_function.py theo duong dan, dat ten rieng de khong trung nhau."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def create_tables():
    db = boto3.client("dynamodb")
    s = {"AttributeType": "S"}
    db.create_table(
        TableName="Resources",
        KeySchema=[{"AttributeName": "resourceId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "resourceId", **s}],
        BillingMode="PAY_PER_REQUEST",
    )
    db.create_table(
        TableName="Bookings",
        KeySchema=[{"AttributeName": "bookingId", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": n, **s}
            for n in ("bookingId", "studentId", "createdAt", "status", "startTime")
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "StudentIndex",
                "KeySchema": [
                    {"AttributeName": "studentId", "KeyType": "HASH"},
                    {"AttributeName": "createdAt", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "StatusIndex",
                "KeySchema": [
                    {"AttributeName": "status", "KeyType": "HASH"},
                    {"AttributeName": "startTime", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    db.create_table(
        TableName="BookingSlots",
        KeySchema=[
            {"AttributeName": "resourceId", "KeyType": "HASH"},
            {"AttributeName": "slotStart", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "resourceId", **s},
            {"AttributeName": "slotStart", **s},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    # Tao bang Users de kiem tra quyen nguoi duyet
    db.create_table(
        TableName="Users",
        KeySchema=[
            {"AttributeName": "userId", "KeyType": "HASH"}
        ],
        AttributeDefinitions=[
            {"AttributeName": "userId", "AttributeType": "S"}
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    # Them tai khoan mau
    users_table = boto3.resource("dynamodb").Table("Users")

    users_table.put_item(Item={
        "userId": "L01",
        "role": "LECTURER",
        "status": "ACTIVE",
    })

    users_table.put_item(Item={
        "userId": "A01",
        "role": "ADMIN",
        "status": "ACTIVE",
    })

    users_table.put_item(Item={
        "userId": "S1",
        "role": "STUDENT",
        "status": "ACTIVE",
    })

    users_table.put_item(Item={
        "userId": "L02",
        "role": "LECTURER",
        "status": "INACTIVE",
    })
    boto3.resource("dynamodb").Table("Resources").put_item(Item={
        "resourceId": RESOURCE_ID, "resourceType": "LAB", "name": "Lab 1", "status": "AVAILABLE",
    })


class Seeder:
    """Tao booking PENDING + cac slot, giong du lieu booking_handler ghi ra."""

    def __init__(self):
        ddb = boto3.resource("dynamodb")
        self.bookings = ddb.Table("Bookings")
        self.slots = ddb.Table("BookingSlots")

    def booking(self, booking_id, start, end, status="PENDING", slots=None, resource_id=RESOURCE_ID):
        self.bookings.put_item(Item={
            "bookingId": booking_id,
            "studentId": "S1",
            "resourceId": resource_id,
            "resourceType": "LAB",
            "startTime": start,
            "endTime": end,
            "status": status,
            "createdAt": "2030-01-01T00:00:00Z",
        })
        for slot in (slots or []):
            self.slot(slot, booking_id, resource_id)

    def slot(self, slot_start, booking_id, resource_id=RESOURCE_ID):
        self.slots.put_item(Item={
            "resourceId": resource_id, "slotStart": slot_start, "bookingId": booking_id,
        })

    def get_booking(self, booking_id):
        return self.bookings.get_item(Key={"bookingId": booking_id}, ConsistentRead=True).get("Item")

    def slot_owner(self, slot_start, resource_id=RESOURCE_ID):
        item = self.slots.get_item(Key={"resourceId": resource_id, "slotStart": slot_start}).get("Item")
        return item["bookingId"] if item else None


@pytest.fixture
def aws():
    with mock_aws():
        create_tables()
        yield Seeder()


@pytest.fixture
def approval(aws):
    # Import trong mock_aws de boto3.resource o dau module dung DynamoDB gia
    return load_module(APPROVAL_HANDLER, "approval_handler_under_test")


@pytest.fixture
def booking_module(aws):
    if not BOOKING_HANDLER.exists():
        pytest.skip(f"Khong tim thay {BOOKING_HANDLER}")
    return load_module(BOOKING_HANDLER, "booking_handler_under_test")
