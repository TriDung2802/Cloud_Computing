
import json
import os
import io
import logging
import base64

import boto3
import qrcode

from botocore.exceptions import ClientError
from qr_report import build_qr_content


logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3")

BOOKINGS_TABLE = os.environ["BOOKINGS_TABLE"]
USERS_TABLE = os.environ["USERS_TABLE"]
ASSETS_BUCKET = os.environ["ASSETS_BUCKET"]

table = dynamodb.Table(BOOKINGS_TABLE)
users_table = dynamodb.Table(USERS_TABLE)


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS"
        },
        "body": json.dumps(body, ensure_ascii=False)
    }


def get_current_user(event):
    """Get and validate user from Users table."""

    params = event.get("queryStringParameters") or {}
    user_id = params.get("userId")

    if not user_id and event.get("body"):
        body = event["body"]

        if isinstance(body, str):
            body = json.loads(body)

        user_id = body.get("userId")

    if not user_id:
        return None, response(400, {
            "message": "userId is required"
        })

    result = users_table.get_item(
        Key={"userId": user_id},
        ConsistentRead=True
    )

    user = result.get("Item")

    if not user:
        return None, response(403, {
            "message": "User not found"
        })

    if user.get("status") != "ACTIVE":
        return None, response(403, {
            "message": "User account is not active"
        })

    if user.get("role") not in ["STUDENT", "LECTURER", "ADMIN"]:
        return None, response(403, {
            "message": "Invalid user role"
        })

    if user.get("role") == "STUDENT" and not user.get("studentId"):
        return None, response(403, {
            "message": "Student account has no studentId"
        })

    return user, None


def get_booking_id(event):
    """Extract bookingId from API Gateway event."""

    path_params = event.get("pathParameters") or {}

    booking_id = (
        path_params.get("id")
        or path_params.get("bookingId")
    )

    if not booking_id and event.get("body"):
        body = event["body"]

        if isinstance(body, str):
            body = json.loads(body)

        booking_id = body.get("bookingId")

    if not booking_id:
        booking_id = event.get("bookingId")

    if not isinstance(booking_id, str) or not booking_id.strip():
        return None

    return booking_id.strip()


def get_booking(booking_id):
    """Read booking from DynamoDB."""

    result = table.get_item(
        Key={"bookingId": booking_id},
        ConsistentRead=True
    )

    return result.get("Item")


def check_booking_access(booking, user):
    """Students can only access their own bookings."""

    if user.get("role") == "STUDENT":
        if booking.get("studentId") != user.get("studentId"):
            return response(403, {
                "message": "You cannot access another student's booking"
            })

    return None


def generate_qr(booking_id, booking):
    """Generate QR image and upload it to private S3."""

    qr_content = build_qr_content(booking)

    qr_image = qrcode.make(qr_content)

    image_buffer = io.BytesIO()
    qr_image.save(image_buffer, format="PNG")

    image_bytes = image_buffer.getvalue()
    object_key = f"qr-codes/{booking_id}.png"

    s3.put_object(
        Bucket=ASSETS_BUCKET,
        Key=object_key,
        Body=image_bytes,
        ContentType="image/png",
        ServerSideEncryption="AES256"
    )

    logger.info(
        "QR code uploaded: bookingId=%s, key=%s",
        booking_id,
        object_key
    )

    return response(200, {
        "message": "QR code generated successfully",
        "bookingId": booking_id,
        "key": object_key,
        "imageBase64": base64.b64encode(image_bytes).decode("ascii")
    })


def get_existing_qr(booking_id):
    """Retrieve an existing QR image from S3."""

    object_key = f"qr-codes/{booking_id}.png"

    try:
        result = s3.get_object(
            Bucket=ASSETS_BUCKET,
            Key=object_key
        )

        image_bytes = result["Body"].read()

        return response(200, {
            "message": "QR code retrieved successfully",
            "bookingId": booking_id,
            "key": object_key,
            "imageBase64": base64.b64encode(image_bytes).decode("ascii")
        })

    except ClientError as error:
        error_code = error.response.get("Error", {}).get("Code")

        if error_code in ["NoSuchKey", "404", "NotFound"]:
            return response(404, {
                "message": "QR code has not been generated yet"
            })

        raise


def lambda_handler(event, context):
    try:
        method = event.get("httpMethod", "")

        if method == "OPTIONS":
            return response(200, {"message": "OK"})

        if method not in ["GET", "POST"]:
            return response(405, {
                "message": "Method not allowed"
            })

        # Validate user.
        user, auth_error = get_current_user(event)

        if auth_error:
            return auth_error

        # Get booking ID.
        booking_id = get_booking_id(event)

        if not booking_id:
            return response(400, {
                "message": "bookingId is required"
            })

        # Read booking.
        booking = get_booking(booking_id)

        if not booking:
            return response(404, {
                "message": "Booking not found"
            })

        # Check booking ownership.
        access_error = check_booking_access(booking, user)

        if access_error:
            return access_error

        # QR is only available for approved bookings.
        if booking.get("status") != "APPROVED":
            return response(409, {
                "message": "QR code is only available for APPROVED bookings"
            })

        # GET: retrieve existing QR.
        if method == "GET":
            return get_existing_qr(booking_id)

        # POST: only staff can generate QR.
        if method == "POST":
            if user.get("role") not in ["LECTURER", "ADMIN"]:
                return response(403, {
                    "message": "Only LECTURER or ADMIN can generate QR codes"
                })

            return generate_qr(booking_id, booking)

    except ValueError as error:
        return response(400, {
            "message": str(error)
        })

    except Exception:
        logger.exception("QR handler failed")

        return response(500, {
            "message": "QR operation failed"
        })
