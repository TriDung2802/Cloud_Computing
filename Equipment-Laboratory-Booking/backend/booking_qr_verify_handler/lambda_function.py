import json
import os
import base64
import logging
import boto3
from qr_report import parse_qr_content, verify_qr_for_booking

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource("dynamodb")
BOOKINGS_TABLE = os.environ["BOOKINGS_TABLE"]
table = dynamodb.Table(BOOKINGS_TABLE)

def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "POST,OPTIONS"
        },
        "body": json.dumps(body, ensure_ascii=False)
    }

def lambda_handler(event, context):
    try:
        if event.get("httpMethod") == "OPTIONS":
            return response(200, {"message": "OK"})

        body = event.get("body")

        if isinstance(body, str):
            if event.get("isBase64Encoded"):
                body = base64.b64decode(body).decode("utf-8")
            body = json.loads(body) if body else {}

        if not isinstance(body, dict):
            return response(400, {"valid": False, "message": "Invalid request body"})

        qr_content = body.get("qrContent")

        if not isinstance(qr_content, str) or not qr_content.strip():
            return response(400, {
                "valid": False,
                "message": "qrContent is required"
            })

        # Kiểm tra định dạng và chữ ký HMAC.
        try:
            qr_data = parse_qr_content(qr_content.strip())
        except Exception:
            return response(400, {
                "valid": False,
                "message": "QR signature or content is invalid"
            })

        booking_id = qr_data.get("bookingId")

        # Đọc booking mới nhất từ DynamoDB.
        result = table.get_item(
            Key={"bookingId": booking_id},
            ConsistentRead=True
        )

        booking = result.get("Item")

        if not booking:
            return response(404, {
                "valid": False,
                "message": "Booking not found"
            })

        # Đối chiếu chữ ký, thông tin và trạng thái booking.
        if not verify_qr_for_booking(qr_content.strip(), booking):
            return response(200, {
                "valid": False,
                "message": "Booking is not approved or QR data does not match"
            })

        logger.info("QR verified successfully: bookingId=%s", booking_id)

        return response(200, {
            "valid": True,
            "message": "QR code is valid",
            "booking": {
                "bookingId": booking.get("bookingId"),
                "studentId": booking.get("studentId"),
                "resourceId": booking.get("resourceId"),
                "resourceType": booking.get("resourceType"),
                "startTime": booking.get("startTime"),
                "endTime": booking.get("endTime"),
                "status": booking.get("status")
            }
        })

    except Exception:
        logger.exception("QR verification failed")
        return response(500, {
            "valid": False,
            "message": "Internal server error"
        })
