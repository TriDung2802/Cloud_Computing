import json
import os
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
booking_table = dynamodb.Table(os.environ["BOOKINGS_TABLE"])

VALID_STATUSES = {"PENDING", "APPROVED", "REJECTED"}

def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body, ensure_ascii=False, default=str)
    }

def get_booking_list(event):
    params = event.get("queryStringParameters") or {}
    status = params.get("status")
    if status:
        status = status.strip().upper()
        if status not in VALID_STATUSES:
            return response(400, {
                "message": "Invalid status",
                "validStatuses": sorted(VALID_STATUSES)
            })

        statuses = [status]
    else:
        statuses = sorted(VALID_STATUSES)

    bookings = []
    for current_status in statuses:
        result = booking_table.query(
            IndexName="StatusIndex",
            KeyConditionExpression=Key("status").eq(current_status)
        )
        bookings.extend(result.get("Items", []))
        while "LastEvaluatedKey" in result:
            result = booking_table.query(
                IndexName="StatusIndex",
                KeyConditionExpression=Key("status").eq(current_status),
                ExclusiveStartKey=result["LastEvaluatedKey"]
            )
            bookings.extend(result.get("Items", []))

    bookings.sort(
        key=lambda item: item.get("startTime", ""),
        reverse=False
    )

    return response(200, {
        "count": len(bookings),
        "bookings": bookings
    })

def get_booking_detail(booking_id):
    if not booking_id:
        return response(400, {
            "message": "Booking ID is required"
        })

    result = booking_table.get_item(
        Key={"bookingId": booking_id}
    )
    booking = result.get("Item")
    if not booking:
        return response(404, {
            "message": "Booking not found"
        })

    return response(200, {
        "booking": booking
    })

def lambda_handler(event, context):
    try:
        method = event.get("httpMethod", "")
        if method == "OPTIONS":
            return response(200, {"message": "CORS OK"})

        if method != "GET":
            return response(405, {
                "message": "Method not allowed"
            })

        path_params = event.get("pathParameters") or {}
        booking_id = path_params.get("id")
        if booking_id:
            return get_booking_detail(booking_id)

        return get_booking_list(event)

    except ClientError as error:
        print("DynamoDB error:", error.response.get("Error", {}))

        return response(500, {
            "message": "Internal server error"
        })

    except Exception as error:
        print("Unexpected error:", str(error))

        return response(500, {
            "message": "Internal server error"
        })
