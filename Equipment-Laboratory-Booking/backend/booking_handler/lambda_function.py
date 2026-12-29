
import json
import logging
import os
import boto3
import uuid
from botocore.exceptions import ClientError

from datetime import datetime, timezone, timedelta

logger = logging.getLogger("booking_handler")
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

dynamodb = boto3.resource("dynamodb")

booking_table = dynamodb.Table(os.environ["BOOKINGS_TABLE"])
slots_table = dynamodb.Table(os.environ["BOOKING_SLOTS_TABLE"])
resources_table = dynamodb.Table(os.environ["RESOURCES_TABLE"])

# Múi giờ Việt Nam UTC+7
VIETNAM_TZ = timezone(timedelta(hours=7))


def log_event(level, event_name, **fields):
    """Ghi 1 dong log dang JSON (de loc bang CloudWatch Logs Insights).
    Chi ghi ID, trang thai va ma loi; KHONG ghi body request, ly do (reason) hay thong tin dang nhap."""
    logger.log(level, json.dumps({"event": event_name, **fields}, default=str))


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, ensure_ascii=False)
    }


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if isinstance(body, str):
            try:
                body = json.loads(body)
            except json.JSONDecodeError:
                return response(400, {
                    "message": "Request body is not valid JSON"
                })
        elif body is None:
            body = event

        if not isinstance(body, dict):
            return response(400, {
                "message": "Request body must be a JSON object"
            })

        student_id = body.get("studentId")
        resource_id = body.get("resourceId")
        start_time = body.get("startTime")
        end_time = body.get("endTime")

        # Bat buoc co du 4 truong va deu la chuoi khong rong
        if not all(isinstance(v, str) and v.strip()
                   for v in [student_id, resource_id, start_time, end_time]):
            return response(400, {
                "message": "Missing required fields"
            })

        # Parse timestamps
        try:
            start = datetime.fromisoformat(
                start_time.replace("Z", "+00:00")
            )
            end = datetime.fromisoformat(
                end_time.replace("Z", "+00:00")
            )
        except (ValueError, AttributeError):
            return response(400, {
                "message": "Invalid timestamp format"
            })

        if start.tzinfo is None or end.tzinfo is None:
            return response(400, {
                "message": "Timestamps must include timezone"
            })

        # Normalize to UTC
        start = start.astimezone(timezone.utc)
        end = end.astimezone(timezone.utc)

        if end <= start:
            return response(400, {
                "message": "End time must be after start time"
            })

        if (
            start.minute != 0 or
            start.second != 0 or
            start.microsecond != 0
        ):
            return response(400, {
                "message": "Start time must be on the hour"
            })

        if (
            end.minute != 0 or
            end.second != 0 or
            end.microsecond != 0
        ):
            return response(400, {
                "message": "End time must be on the hour"
            })

        # Check booking is in the future
        if start <= datetime.now(timezone.utc):
            return response(400, {
                "message": "Booking must be in the future"
            })

        # Convert to Vietnam local time for business rules
        start_local = start.astimezone(VIETNAM_TZ)
        end_local = end.astimezone(VIETNAM_TZ)

        # Operating hours: 07:00 - 17:00
        if start_local.hour < 7 or start_local.hour >= 17:
            return response(400, {
                "message": "Start time must be between 07:00 and 16:00"
            })

        if end_local.hour > 17:
            return response(400, {
                "message": "End time must not exceed 17:00"
            })

        # Booking must end on the same local date
        if start_local.date() != end_local.date():
            return response(400, {
                "message": "Booking cannot extend to the next day"
            })

        # Only allow durations of 1, 2, or 3 hours
        duration = (end - start).total_seconds() / 3600

        if duration not in [1, 2, 3]:
            return response(400, {
                "message": "Booking duration must be 1, 2, or 3 hours"
            })

        # Check resource
        resource_result = resources_table.get_item(
            Key={"resourceId": resource_id}
        )

        resource = resource_result.get("Item")

        if not resource:
            return response(404, {
                "message": "Resource not found"
            })

        if resource.get("status") != "AVAILABLE":
            return response(409, {
                "message": "Resource is not available"
            })

        # Generate hourly slots
        slots = []
        current = start

        while current < end:
            slots.append(
                current.strftime("%Y-%m-%dT%H:%M:%SZ")
            )
            current += timedelta(hours=1)

        # Create booking
        booking_id = str(uuid.uuid4())

        created_at = datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )

        booking_item = {
            "bookingId": booking_id,
            "studentId": student_id,
            "resourceId": resource_id,
            "resourceType": resource.get("resourceType"),
            "startTime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endTime": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": "PENDING",
            "createdAt": created_at
        }

        transaction_items = [
            {
                "Put": {
                    "TableName": os.environ["BOOKINGS_TABLE"],
                    "Item": booking_item
                }
            }
        ]

        for slot in slots:
            transaction_items.append({
                "Put": {
                    "TableName": os.environ["BOOKING_SLOTS_TABLE"],
                    "Item": {
                        "resourceId": resource_id,
                        "slotStart": slot,
                        "bookingId": booking_id
                    },
                    "ConditionExpression": "attribute_not_exists(resourceId)"
                }
            })

        dynamodb.meta.client.transact_write_items(
            TransactItems=transaction_items
        )

        log_event(logging.INFO, "booking_created", bookingId=booking_id,
                  resourceId=resource_id, slots=len(slots))
        return response(201, {
            "message": "Booking created successfully",
            "booking": booking_item,
            "reservedSlots": slots
        })

    except dynamodb.meta.client.exceptions.TransactionCanceledException:
        log_event(logging.WARNING, "slot_conflict", resourceId=resource_id)
        return response(409, {
            "message": "This time slot is already booked"
        })

    except Exception as error:
        code = error.response["Error"]["Code"] if isinstance(error, ClientError) else type(error).__name__
        log_event(logging.ERROR, "unhandled_error", errorType=code)

        return response(500, {
            "message": "Internal server error"
        })