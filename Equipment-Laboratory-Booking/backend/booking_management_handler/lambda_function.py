
import json
import os
import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")

booking_table = dynamodb.Table(os.environ["BOOKINGS_TABLE"])
users_table = dynamodb.Table(os.environ.get("USERS_TABLE", "Users"))

VALID_STATUSES = {"PENDING", "APPROVED", "REJECTED"}
VALID_ROLES = {"STUDENT", "LECTURER", "ADMIN"}


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type,Authorization"
        },
        "body": json.dumps(body, ensure_ascii=False, default=str)
    }


def get_current_user(event):
    params = event.get("queryStringParameters") or {}
    user_id = params.get("userId")

    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        return None, response(400, {
            "message": "userId is required"
        })

    result = users_table.get_item(
        Key={"userId": user_id.strip()}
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

    role = user.get("role")

    if role not in VALID_ROLES:
        return None, response(403, {
            "message": "Invalid user role"
        })

    if role == "STUDENT" and not user.get("studentId"):
        return None, response(403, {
            "message": "Student account is missing studentId"
        })

    return user, None


def get_booking_list(event, user):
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
        query_args = {
            "IndexName": "StatusIndex",
            "KeyConditionExpression": Key("status").eq(current_status)
        }

        # Students can only retrieve their own bookings.
        if user["role"] == "STUDENT":
            query_args["FilterExpression"] = Attr(
                "studentId"
            ).eq(user["studentId"])

        result = booking_table.query(**query_args)
        bookings.extend(result.get("Items", []))

        while "LastEvaluatedKey" in result:
            query_args["ExclusiveStartKey"] = result["LastEvaluatedKey"]
            result = booking_table.query(**query_args)
            bookings.extend(result.get("Items", []))

    bookings.sort(
        key=lambda item: item.get("startTime", ""),
        reverse=False
    )

    return response(200, {
        "count": len(bookings),
        "bookings": bookings
    })


def get_booking_detail(booking_id, user):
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

    # Students may only view their own bookings.
    if (
        user["role"] == "STUDENT"
        and booking.get("studentId") != user.get("studentId")
    ):
        return response(403, {
            "message": "You are not allowed to view this booking"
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

        user, auth_error = get_current_user(event)

        if auth_error:
            return auth_error

        path_params = event.get("pathParameters") or {}
        booking_id = path_params.get("id")

        if booking_id:
            return get_booking_detail(booking_id, user)

        return get_booking_list(event, user)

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
