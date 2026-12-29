"""Kiem thu QR content va report (khong can AWS)."""
import importlib.util
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[1] / "backend" / "report_utils" / "qr_report.py"
spec = importlib.util.spec_from_file_location("qr_report", MODULE)
qr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qr)

APPROVED = {"bookingId": "b-1", "resourceId": "LAB#LAB001", "studentId": "S1",
            "startTime": "2030-01-01T01:00:00Z", "endTime": "2030-01-01T03:00:00Z",
            "status": "APPROVED"}


@pytest.fixture
def secret(monkeypatch):
    monkeypatch.setenv("QR_SECRET", "test-only-secret")


# ---------------------------------------------------------------- QR
def test_qr_content_is_tied_to_booking(secret):
    content = qr.build_qr_content(APPROVED)
    assert content.startswith("ELB1|b-1|LAB#LAB001|2030-01-01T01:00:00Z|2030-01-01T03:00:00Z|")
    assert qr.parse_qr_content(content)["bookingId"] == "b-1"
    assert qr.verify_qr_for_booking(content, APPROVED)


def test_qr_is_deterministic_and_unique_per_booking(secret):
    other = {**APPROVED, "bookingId": "b-2"}
    assert qr.build_qr_content(APPROVED) == qr.build_qr_content(APPROVED)
    assert qr.build_qr_content(APPROVED) != qr.build_qr_content(other)


def test_tampered_qr_is_rejected(secret):
    content = qr.build_qr_content(APPROVED).replace("b-1", "b-9")
    with pytest.raises(qr.QRError):
        qr.parse_qr_content(content)
    assert not qr.verify_qr_for_booking(content, {**APPROVED, "bookingId": "b-9"})


def test_qr_does_not_match_other_or_cancelled_booking(secret):
    content = qr.build_qr_content(APPROVED)
    assert not qr.verify_qr_for_booking(content, {**APPROVED, "bookingId": "b-2"})
    assert not qr.verify_qr_for_booking(content, {**APPROVED, "status": "REJECTED"})


@pytest.mark.parametrize("booking", [
    {**APPROVED, "status": "PENDING"},     # chua duyet
    {**APPROVED, "status": "REJECTED"},    # bi tu choi
    {**APPROVED, "bookingId": ""},         # thieu bookingId
    {**APPROVED, "resourceId": "A|B"},     # chua ky tu phan cach
    "not-a-dict",
])
def test_qr_requires_valid_approved_booking(secret, booking):
    with pytest.raises(qr.QRError):
        qr.build_qr_content(booking)


@pytest.mark.parametrize("content", ["", "hello", "ELB1|a|b|c|d", "XXX1|a|b|c|d|e", 123])
def test_garbage_qr_is_rejected(secret, content):
    with pytest.raises(qr.QRError):
        qr.parse_qr_content(content)


def test_qr_needs_secret_from_environment(monkeypatch):
    monkeypatch.delenv("QR_SECRET", raising=False)
    with pytest.raises(qr.QRError):
        qr.build_qr_content(APPROVED)


# ---------------------------------------------------------------- Report
BOOKINGS = [
    APPROVED,                                                                     # 01/01, 2h
    {**APPROVED, "bookingId": "b-2", "status": "PENDING"},
    {**APPROVED, "bookingId": "b-3", "status": "REJECTED", "resourceId": "EQUIPMENT#EQ001"},
    {**APPROVED, "bookingId": "b-4", "resourceId": "EQUIPMENT#EQ001",             # 02/01, 1h
     "startTime": "2030-01-02T02:00:00Z", "endTime": "2030-01-02T03:00:00Z"},
    {"bookingId": "broken", "status": "PENDING"},                                 # thieu thoi gian
]


def test_report_aggregates_by_status_resource_and_date():
    report = qr.build_booking_report(BOOKINGS)
    assert report["totalBookings"] == 4
    assert report["byStatus"] == {"APPROVED": 2, "PENDING": 1, "REJECTED": 1}
    assert report["byResource"] == {
        "EQUIPMENT#EQ001": {"total": 2, "approvedHours": 1},
        "LAB#LAB001": {"total": 2, "approvedHours": 2},
    }
    assert report["byDate"] == {"2030-01-01": 3, "2030-01-02": 1}
    assert report["skipped"] == 1


def test_report_filters_by_vietnam_date():
    # 2030-01-01T18:00Z = 01:00 ngay 02/01 gio Viet Nam
    late = {**APPROVED, "bookingId": "b-5", "startTime": "2030-01-01T18:00:00Z",
            "endTime": "2030-01-01T19:00:00Z"}
    report = qr.build_booking_report(BOOKINGS + [late], start_date="2030-01-02", end_date="2030-01-02")
    assert report["totalBookings"] == 2
    assert report["byDate"] == {"2030-01-02": 2}


def test_report_empty_and_invalid_input():
    assert qr.build_booking_report([])["totalBookings"] == 0
    with pytest.raises(ValueError):
        qr.build_booking_report("not-a-list")
    with pytest.raises(ValueError):
        qr.build_booking_report([], start_date="2030-02-01", end_date="2030-01-01")
