import json
import os
import uuid
import boto3

from botocore.exceptions import ClientError

sfn = boto3.client("stepfunctions")

STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body, ensure_ascii=False, default=str)
    }


def lambda_handler(event, context):
    try:
        method = event.get("httpMethod", "")

        if method == "OPTIONS":
            return response(200, {"message": "CORS OK"})

        if method != "POST":
            return response(405, {"message": "Method not allowed"})

        path_params = event.get("pathParameters") or {}
        booking_id = path_params.get("id")

        if not booking_id:
            return response(400, {
                "message": "Booking ID is required"
            })

        try:
            body = event.get("body") or "{}"

            if isinstance(body, str):
                body = json.loads(body)

            if not isinstance(body, dict):
                raise ValueError("Request body must be a JSON object")

        except (json.JSONDecodeError, ValueError):
            return response(400, {
                "message": "Invalid JSON request body"
            })

        action = body.get("action", "")
        approver_id = body.get("approverId", "").strip()
        reason = body.get("reason", "").strip()

        if action not in {"APPROVE", "REJECT"}:
            return response(400, {
                "message": "Action must be APPROVE or REJECT"
            })

        if not approver_id:
            return response(400, {
                "message": "Approver ID is required"
            })

        if len(reason) > 500:
            return response(400, {
                "message": "Reason must not exceed 500 characters"
            })

        execution_input = {
            "bookingId": booking_id,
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
        print("Step Functions error:", error.response.get("Error", {}))

        return response(500, {
            "message": "Unable to start approval workflow"
        })

    except Exception as error:
        print("Unexpected error:", str(error))

        return response(500, {
            "message": "Internal server error"
        })
