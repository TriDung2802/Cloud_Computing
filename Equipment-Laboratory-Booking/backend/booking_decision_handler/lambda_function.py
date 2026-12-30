import json
import os
import uuid

import boto3
from botocore.exceptions import ClientError

sfn = boto3.client("stepfunctions")
dynamodb = boto3.resource("dynamodb")

STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]
USERS_TABLE = os.environ.get("USERS_TABLE", "Users")
users_table = dynamodb.Table(USERS_TABLE)

APPROVER_ROLES = {"LECTURER", "ADMIN"}
MAX_REASON_LENGTH = 500


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type,Authorization"
        },
        "body": json.dumps(body, ensure_ascii=False, default=str)
    }


def check_approver(approver_id):
    result = users_table.get_item(Key={"userId": approver_id})
    user = result.get("Item")

    if not user:
        return False, "Approver not found"

    if user.get("status") != "ACTIVE":
        return False, "Approver account is not active"

    if user.get("role") not in APPROVER_ROLES:
        return False, "Only LECTURER or ADMIN can approve or reject bookings"

    return True, None


def lambda_handler(event, context):
    try:
        method = event.get("httpMethod", "")

        if method == "OPTIONS":
            return response(200, {"message": "CORS OK"})

        if method != "POST":
            return response(405, {"message": "Method not allowed"})

        path_params = event.get("pathParameters") or {}
        booking_id = path_params.get("id")

        if not isinstance(booking_id, str) or not booking_id.strip():
            return response(400, {"message": "Booking ID is required"})

        raw_body = event.get("body") or "{}"

        try:
            body = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
        except json.JSONDecodeError:
            return response(400, {"message": "Invalid JSON request body"})

        if not isinstance(body, dict):
            return response(400, {"message": "Request body must be a JSON object"})

        action = body.get("action")
        approver_id = body.get("approverId")
        reason = body.get("reason", "")

        if not isinstance(action, str) or action.strip().upper() not in {"APPROVE", "REJECT"}:
            return response(400, {"message": "Action must be APPROVE or REJECT"})

        if not isinstance(approver_id, str) or not approver_id.strip():
            return response(400, {"message": "Approver ID is required"})

        if not isinstance(reason, str):
            return response(400, {"message": "Reason must be a string"})

        action = action.strip().upper()
        approver_id = approver_id.strip()
        reason = reason.strip()

        if len(reason) > MAX_REASON_LENGTH:
            return response(400, {"message": "Reason must not exceed 500 characters"})

        # Check role before starting Step Functions
        allowed, error_message = check_approver(approver_id)

        if not allowed:
            return response(403, {"message": error_message})

        execution_input = {
            "bookingId": booking_id.strip(),
            "action": action,
            "approverId": approver_id,
            "reason": reason
        }

        result = sfn.start_execution(
            stateMachineArn=STATE_MACHINE_ARN,
            name=f"approval-{uuid.uuid4().hex}",
            input=json.dumps(execution_input)
        )

        return response(202, {
            "message": "Approval request submitted",
            "bookingId": booking_id,
            "action": action,
            "executionArn": result["executionArn"],
            "startDate": result["startDate"]
        })

    except ClientError as error:
        print("AWS service error:", error.response.get("Error", {}))
        return response(500, {"message": "Unable to process approval request"})

    except Exception as error:
        print("Unexpected error:", repr(error))
        return response(500, {"message": "Internal server error"})
