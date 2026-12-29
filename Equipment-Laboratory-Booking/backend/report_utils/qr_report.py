"""
QR code content + booking report helpers (Week 4).

Khong dung thu vien ngoai: chi tao NOI DUNG (chuoi) de ma hoa vao QR.
Frontend / app co the dung bat ky thu vien QR nao de ve chuoi nay thanh hinh.

Noi dung QR:  ELB1|<bookingId>|<resourceId>|<startTime>|<endTime>|<signature>
- signature = HMAC-SHA256 (16 ky tu hex dau) tren phan truoc no, khoa lay tu
  bien moi truong QR_SECRET -> khong ghi khoa trong code.
- Chi booking APPROVED moi duoc tao QR.
"""
import hashlib
import hmac
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

QR_PREFIX = "ELB1"
SEPARATOR = "|"
VIETNAM_TZ = timezone(timedelta(hours=7))
REQUIRED_FIELDS = ("bookingId", "resourceId", "startTime", "endTime")


class QRError(ValueError):
    """Booking khong hop le de tao QR, hoac noi dung QR sai / bi sua."""


def _secret():
    secret = os.environ.get("QR_SECRET")
    if not secret:
        raise QRError("QR_SECRET environment variable is not set")
    return secret.encode("utf-8")


def _sign(body):
    return hmac.new(_secret(), body.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def build_qr_content(booking):
    """Tao chuoi QR cho mot booking da APPROVED."""
    if not isinstance(booking, dict):
        raise QRError("booking must be a dict")
    if booking.get("status") != "APPROVED":
        raise QRError("Only APPROVED bookings can have a QR code")
    for field in REQUIRED_FIELDS:
        value = booking.get(field)
        if not isinstance(value, str) or not value.strip():
            raise QRError(f"{field} is required")
        if SEPARATOR in value:
            raise QRError(f"{field} must not contain '{SEPARATOR}'")
    body = SEPARATOR.join([QR_PREFIX] + [booking[f] for f in REQUIRED_FIELDS])
    return f"{body}{SEPARATOR}{_sign(body)}"


def parse_qr_content(content):
    """Doc chuoi QR, kiem tra chu ky. Tra ve dict bookingId/resourceId/startTime/endTime."""
    if not isinstance(content, str):
        raise QRError("QR content must be a string")
    parts = content.split(SEPARATOR)
    if len(parts) != len(REQUIRED_FIELDS) + 2 or parts[0] != QR_PREFIX:
        raise QRError("Unrecognised QR content")
    body, signature = SEPARATOR.join(parts[:-1]), parts[-1]
    if not hmac.compare_digest(signature, _sign(body)):
        raise QRError("QR signature is invalid (content was changed)")
    return dict(zip(REQUIRED_FIELDS, parts[1:-1]))


def verify_qr_for_booking(content, booking):
    """True neu QR dung chu ky, khop booking va booking van con APPROVED."""
    try:
        data = parse_qr_content(content)
    except QRError:
        return False
    return booking.get("status") == "APPROVED" and all(
        data[f] == booking.get(f) for f in REQUIRED_FIELDS)


# ---------------------------------------------------------------- Report
def _parse_utc(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def build_booking_report(bookings, start_date=None, end_date=None):
    """
    Tong hop danh sach booking (item tu bang Bookings).

    start_date / end_date: "YYYY-MM-DD" theo gio Viet Nam (bao gom ca 2 dau), co the bo trong.
    Booking thieu truong hoac sai dinh dang thoi gian duoc dem vao "skipped", khong lam hong report.
    """
    if not isinstance(bookings, list):
        raise ValueError("bookings must be a list")
    first = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
    last = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None
    if first and last and first > last:
        raise ValueError("start_date must not be after end_date")

    by_status = Counter()
    by_resource = defaultdict(lambda: {"total": 0, "approvedHours": 0})
    by_date = Counter()
    skipped = 0

    for item in bookings:
        try:
            start = _parse_utc(item["startTime"])
            end = _parse_utc(item["endTime"])
            status = item["status"]
            resource_id = item["resourceId"]
        except (KeyError, TypeError, ValueError):
            skipped += 1
            continue
        day = start.astimezone(VIETNAM_TZ).date()
        if (first and day < first) or (last and day > last):
            continue
        by_status[status] += 1
        by_resource[resource_id]["total"] += 1
        if status == "APPROVED":
            by_resource[resource_id]["approvedHours"] += int((end - start).total_seconds() // 3600)
        by_date[day.isoformat()] += 1

    return {
        "period": {"startDate": start_date, "endDate": end_date},
        "totalBookings": sum(by_status.values()),
        "byStatus": dict(sorted(by_status.items())),
        "byResource": {k: by_resource[k] for k in sorted(by_resource)},
        "byDate": dict(sorted(by_date.items())),
        "skipped": skipped,
    }
