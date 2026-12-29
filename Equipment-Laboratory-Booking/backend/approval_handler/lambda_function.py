"""
approval_handler - duyet / tu choi booking (Equipment and Laboratory Booking System).

Input (goi truc tiep tu Step Functions hoac Lambda test event):
    {
      "bookingId": "<uuid>",
      "action": "APPROVE" | "REJECT",
      "approverId": "L01",          # bat buoc, phai la LECTURER/ADMIN ACTIVE trong bang Users
      "reason": "Lab bao tri"       # tuy chon, toi da 500 ky tu
    }

Input qua API Gateway (Lambda proxy): cac truong tren nam trong event["body"] (chuoi JSON);
bookingId cung co the nam o event["pathParameters"]["id"].

Ket qua:
    - Goi truc tiep / Step Functions: tra ve dict phang {"statusCode": ..., "message": ..., ...}
      de Choice state doc duoc $.statusCode.
    - Goi qua API Gateway: tra ve dang proxy {"statusCode", "headers", "body"}.

Bien moi truong: BOOKINGS_TABLE, BOOKING_SLOTS_TABLE, USERS_TABLE (mac dinh Users), LOG_LEVEL (mac dinh INFO)
Quyen IAM can co: dynamodb:GetItem, dynamodb:UpdateItem tren Bookings;
                  dynamodb:DeleteItem tren BookingSlots (dung trong TransactWriteItems).
"""
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger("approval_handler")
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
dynamodb = boto3.resource("dynamodb")
BOOKINGS_TABLE = os.environ["BOOKINGS_TABLE"]
BOOKING_SLOTS_TABLE = os.environ["BOOKING_SLOTS_TABLE"]
USERS_TABLE = os.environ.get("USERS_TABLE", "Users")
booking_table = dynamodb.Table(BOOKINGS_TABLE)
users_table = dynamodb.Table(USERS_TABLE)

# Chi giang vien va admin duoc duyet / tu choi booking
APPROVER_ROLES = {"LECTURER", "ADMIN"}

# action gui len -> trang thai moi cua booking
ACTION_TO_STATUS = {"APPROVE": "APPROVED", "REJECT": "REJECTED"}
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"  # giong dinh dang booking_handler ghi vao DynamoDB
MAX_SLOTS_PER_TRANSACTION = 99      # 1 Update booking + toi da 99 Delete slot = 100 item
MAX_REASON_LENGTH = 500


class BadRequest(Exception):
    """Input sai -> 400."""

class Forbidden(Exception):
    """Nguoi duyet khong ton tai, bi khoa hoac khong co quyen -> 403."""

class Conflict(Exception):
    """Booking da duoc xu ly / slot thuoc booking khac -> 409."""

    def __init__(self, message, current_status=None):
        super().__init__(message)
        self.current_status = current_status


# ---------------------------------------------------------------------------
# Helpers

def log_event(level, event_name, **fields):
    """Ghi 1 dong log dang JSON (de loc bang CloudWatch Logs Insights).
    Chi ghi ID, trang thai va ma loi; KHONG ghi body request, ly do (reason) hay thong tin dang nhap."""
    logger.log(level, json.dumps({"event": event_name, **fields}, default=str))
# ---------------------------------------------------------------------------
def to_jsonable(value):
    """Doi Decimal (kieu so cua DynamoDB) sang int/float de json.dumps duoc."""
    if isinstance(value, list):
        return [to_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


def build_response(status_code, body, is_http):
    body = to_jsonable(body)
    if is_http:
        return {
            "statusCode": status_code,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(body, ensure_ascii=False),
        }
    # Step Functions / goi truc tiep: tra dict phang
    return {"statusCode": status_code, **body}


def parse_event(event):
    """Tra ve (payload: dict, is_http: bool). Nem BadRequest neu input sai."""
    if not isinstance(event, dict):
        raise BadRequest("Event must be a JSON object")

    is_http = "body" in event
    if not is_http:
        return event, False

    raw = event.get("body")
    if raw is None or raw == "":
        payload = {}
    elif isinstance(raw, str):
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            raise BadRequest("Request body is not valid JSON")
    else:
        payload = raw
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be a JSON object")

    # Cho phep bookingId nam tren path: POST /bookings/{id}/approval
    path_id = (event.get("pathParameters") or {}).get("id")
    if path_id and not payload.get("bookingId"):
        payload["bookingId"] = path_id
    return payload, True


def validate_payload(payload):
    booking_id = payload.get("bookingId")
    if not isinstance(booking_id, str) or not booking_id.strip():
        raise BadRequest("bookingId is required")

    action = payload.get("action")
    if not isinstance(action, str) or action.strip().upper() not in ACTION_TO_STATUS:
        raise BadRequest("action must be APPROVE or REJECT")

    approver_id = payload.get("approverId")
    if not isinstance(approver_id, str) or not approver_id.strip():
        raise BadRequest("approverId is required")

    reason = payload.get("reason")
    if reason is not None:
        if not isinstance(reason, str):
            raise BadRequest("reason must be a string")
        if len(reason) > MAX_REASON_LENGTH:
            raise BadRequest(f"reason must be at most {MAX_REASON_LENGTH} characters")

    return (
        booking_id.strip(),
        action.strip().upper(),
        approver_id.strip() if approver_id else None,
        reason.strip() if reason else None,
    )


def list_slots(start_time, end_time):
    """Tinh lai cac slot 1 gio giong booking_handler: [startTime, endTime)."""
    start = datetime.strptime(start_time, TIME_FORMAT).replace(tzinfo=timezone.utc)
    end = datetime.strptime(end_time, TIME_FORMAT).replace(tzinfo=timezone.utc)
    if end <= start:
        raise ValueError(f"Invalid booking period {start_time} - {end_time}")
    slots = []
    current = start
    while current < end:
        slots.append(current.strftime(TIME_FORMAT))
        current += timedelta(hours=1)
    return slots


def decision_update(new_status, decided_at, approver_id, reason):
    """UpdateExpression dung chung cho approve va reject.
    Dieu kien #s = :pending chan truong hop 2 nguoi duyet cung luc."""
    set_parts = ["#s = :new", "decidedAt = :t"]
    values = {":new": new_status, ":pending": "PENDING", ":t": decided_at}
    if approver_id:
        set_parts.append("decidedBy = :by")
        values[":by"] = approver_id
    if reason:
        set_parts.append("decisionReason = :r")
        values[":r"] = reason
    return {
        "UpdateExpression": "SET " + ", ".join(set_parts),
        "ConditionExpression": "#s = :pending",
        "ExpressionAttributeNames": {"#s": "status"},  # status la reserved word
        "ExpressionAttributeValues": values,
    }

def check_approver(approver_id):
    """Doc role cua nguoi duyet trong bang Users. Chi LECTURER / ADMIN dang ACTIVE moi duoc duyet."""
    user = users_table.get_item(Key={"userId": approver_id}).get("Item")
    if not user:
        raise Forbidden("Approver not found")
    if user.get("status", "ACTIVE") != "ACTIVE":
        raise Forbidden("Approver account is not active")
    if user.get("role") not in APPROVER_ROLES:
        raise Forbidden("Only LECTURER or ADMIN can approve or reject bookings")
    return user


def get_current_status(booking_id):
    item = booking_table.get_item(Key={"bookingId": booking_id}, ConsistentRead=True).get("Item")
    return item.get("status") if item else None


# ---------------------------------------------------------------------------
# Nghiep vu
# ---------------------------------------------------------------------------
def approve_booking(booking_id, decided_at, approver_id, reason):
    update = decision_update("APPROVED", decided_at, approver_id, reason)
    try:
        result = booking_table.update_item(
            Key={"bookingId": booking_id}, ReturnValues="ALL_NEW", **update
        )
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise Conflict("Booking has already been processed", get_current_status(booking_id))
        raise
    return result["Attributes"], []


def reject_booking(booking, decided_at, approver_id, reason):
    booking_id = booking["bookingId"]
    resource_id = booking.get("resourceId")
    start_time = booking.get("startTime")
    end_time = booking.get("endTime")
    if not (resource_id and start_time and end_time):
        raise ValueError(f"Booking {booking_id} is missing resourceId/startTime/endTime")

    slots = list_slots(start_time, end_time)
    if len(slots) > MAX_SLOTS_PER_TRANSACTION:
        raise ValueError(f"Booking {booking_id} has {len(slots)} slots, exceeds transaction limit")

    update = decision_update("REJECTED", decided_at, approver_id, reason)
    items = [{"Update": {"TableName": BOOKINGS_TABLE, "Key": {"bookingId": booking_id}, **update}}]
    for slot in slots:
        items.append({
            "Delete": {
                "TableName": BOOKING_SLOTS_TABLE,
                "Key": {"resourceId": resource_id, "slotStart": slot},
                # Chi xoa slot cua chinh booking nay. Slot khong ton tai thi bo qua (van hop le).
                "ConditionExpression": "attribute_not_exists(resourceId) OR bookingId = :bid",
                "ExpressionAttributeValues": {":bid": booking_id},
            }
        })

    client = dynamodb.meta.client
    try:
        client.transact_write_items(TransactItems=items)
    except client.exceptions.TransactionCanceledException as error:
        reasons = error.response.get("CancellationReasons") or []
        codes = [r.get("Code") for r in reasons]
        if codes and codes[0] == "ConditionalCheckFailed":
            raise Conflict("Booking has already been processed", get_current_status(booking_id))
        if "ConditionalCheckFailed" in codes[1:]:
            raise Conflict("A slot of this booking is held by another booking; nothing was changed",
                           get_current_status(booking_id))
        # Khong co CancellationReasons (hoac TransactionConflict...): doc lai de quyet dinh
        current = get_current_status(booking_id)
        if current != "PENDING":
            raise Conflict("Booking has already been processed", current)
        raise Conflict("Transaction was cancelled (slot conflict or concurrent update); "
                       "nothing was changed, please retry", current)

    rejected = dict(booking)
    rejected.update({"status": "REJECTED", "decidedAt": decided_at})
    if approver_id:
        rejected["decidedBy"] = approver_id
    if reason:
        rejected["decisionReason"] = reason
    return rejected, slots


# ---------------------------------------------------------------------------
# Handler
# ---------------------------------------------------------------------------
def lambda_handler(event, context):
    is_http = isinstance(event, dict) and "body" in event
    try:
        payload, is_http = parse_event(event)
        booking_id, action, approver_id, reason = validate_payload(payload)
        # Kiem tra quyen truoc khi doc booking, de nguoi khong co quyen khong biet booking co ton tai hay khong
        check_approver(approver_id)
        log_event(logging.INFO, "approval_requested", bookingId=booking_id, action=action, approverId=approver_id)

        booking = booking_table.get_item(
            Key={"bookingId": booking_id}, ConsistentRead=True
        ).get("Item")
        if not booking:
            log_event(logging.WARNING, "booking_not_found", bookingId=booking_id)
            return build_response(404, {"message": "Booking not found", "bookingId": booking_id}, is_http)

        # Kiem tra trang thai truoc khi xu ly
        if booking.get("status") != "PENDING":
            log_event(logging.WARNING, "already_processed", bookingId=booking_id, status=booking.get("status"))
            return build_response(409, {
                "message": "Booking has already been processed",
                "bookingId": booking_id,
                "status": booking.get("status"),
            }, is_http)

        decided_at = datetime.now(timezone.utc).strftime(TIME_FORMAT)
        if action == "APPROVE":
            updated, released = approve_booking(booking_id, decided_at, approver_id, reason)
            message = "Booking approved"
        else:
            updated, released = reject_booking(booking, decided_at, approver_id, reason)
            message = "Booking rejected and slots released"

        log_event(logging.INFO, "booking_decided", bookingId=booking_id, status=updated["status"],
                  approverId=approver_id, releasedSlots=len(released))
        return build_response(200, {
            "message": message,
            "bookingId": booking_id,
            "status": updated["status"],
            "booking": updated,
            "releasedSlots": released,
        }, is_http)

    except BadRequest as error:
        log_event(logging.WARNING, "bad_request", detail=str(error))
        return build_response(400, {"message": str(error)}, is_http)
    except Forbidden as error:
        log_event(logging.WARNING, "forbidden", detail=str(error))
        return build_response(403, {"message": str(error)}, is_http)
    except Conflict as error:
        log_event(logging.WARNING, "conflict", detail=str(error), status=error.current_status)
        body = {"message": str(error)}
        if error.current_status:
            body["status"] = error.current_status
        return build_response(409, body, is_http)
    except Exception as error:  # loi khong luong truoc: ghi log CloudWatch, tra 500
        # ClientError -> ma loi DynamoDB (vd ProvisionedThroughputExceededException); loi khac -> ten exception
        code = error.response["Error"]["Code"] if isinstance(error, ClientError) else type(error).__name__
        log_event(logging.ERROR, "unhandled_error", errorType=code)
        return build_response(500, {"message": "Internal server error"}, is_http)
    