import json
import os
import io
import logging
import boto3
import qrcode
import base64
from qr_report import build_qr_content

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3")
BOOKINGS_TABLE = os.environ["BOOKINGS_TABLE"]
ASSETS_BUCKET = os.environ["ASSETS_BUCKET"]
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

        # Get bookingId from API Gateway
        booking_id = None

        path_params = event.get("pathParameters") or {}
        booking_id = path_params.get("id") or path_params.get("bookingId")

        if not booking_id and event.get("body"):
            body = event["body"]
            if isinstance(body, str):
                body = json.loads(body)
            booking_id = body.get("bookingId")

        if not booking_id:
            booking_id = event.get("bookingId")

        if not isinstance(booking_id, str) or not booking_id.strip():
            return response(400, {
                "message": "bookingId is required"
            })

        booking_id = booking_id.strip()

        # Read booking from DynamoDB
        result = table.get_item(
            Key={"bookingId": booking_id},
            ConsistentRead=True
        )

        booking = result.get("Item")

        if not booking:
            return response(404, {
                "message": "Booking not found"
            })

        if booking.get("status") != "APPROVED":
            return response(409, {
                "message": "QR code can only be generated for APPROVED bookings"
            })

        # Generate signed QR content using existing helper
        qr_content = build_qr_content(booking)

        # Generate PNG image
        qr_image = qrcode.make(qr_content)
        image_buffer = io.BytesIO()
        qr_image.save(image_buffer, format="PNG")
        image_buffer.seek(0)

        # Upload image to private S3 bucket
        object_key = f"qr-codes/{booking_id}.png"

        image_bytes = image_buffer.getvalue()

        s3.put_object(
            Bucket=ASSETS_BUCKET,
            Key=object_key,
            Body=image_bytes,
            ContentType="image/png",
            ServerSideEncryption="AES256"
        )

        logger.info(
            "QR code uploaded for bookingId=%s, key=%s",
            booking_id,
            object_key
        )

        return response(200, {
            "message": "QR code generated and uploaded successfully",
            "bookingId": booking_id,
            "bucket": ASSETS_BUCKET,
            "key": object_key,
            "imageBase64": base64.b64encode(image_bytes).decode("ascii")
        })

    except ValueError as error:
        return response(400, {
            "message": str(error)
        })

    except Exception:
        logger.exception("QR generation failed")
        return response(500, {
            "message": "QR generation failed"
        })