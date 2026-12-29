# Monitoring – Week 4

Scope: logging added to `approval_handler` and `booking_handler`, the metrics to watch for
Lambda, Step Functions and SNS, the proposed CloudWatch alarms, and how to read the
Step Functions execution history. Week 2 log groups and SNS metrics are described in
`infrastructure/week2/cloudwatch/README.md`.

> Status: the logging code is in the repository and covered by unit tests
> (`tests/test_logging.py`). It is not yet deployed. The alarms in section 4 are a proposal
> to be created on the team's AWS account (Dũng's Learner Lab).

## 1. Structured logs

Both handlers write one JSON line per important event through Python `logging`
(helper `log_event`). The log level is set by the environment variable `LOG_LEVEL`
(default `INFO`).

| Lambda | Event | Level | Fields |
|---|---|---|---|
| approval_handler | `approval_requested` | INFO | bookingId, action, approverId |
| approval_handler | `booking_decided` | INFO | bookingId, status, approverId, releasedSlots |
| approval_handler | `bad_request` | WARNING | detail |
| approval_handler | `forbidden` | WARNING | detail |
| approval_handler | `booking_not_found` | WARNING | bookingId |
| approval_handler | `already_processed` | WARNING | bookingId, status |
| approval_handler | `conflict` | WARNING | detail, status |
| approval_handler | `unhandled_error` | ERROR | errorType (DynamoDB error code or exception name) |
| booking_handler | `booking_created` | INFO | bookingId, resourceId, slots |
| booking_handler | `slot_conflict` | WARNING | resourceId |
| booking_handler | `unhandled_error` | ERROR | errorType |

Example line in CloudWatch Logs:

```
[INFO]  2026-12-29T12:00:00.000Z  <request-id>  {"event": "booking_decided", "bookingId": "3f1c...", "status": "APPROVED", "approverId": "L01", "releasedSlots": 0}
```

### What is never logged

- The request body, the free-text `reason`, and `studentId`.
- Exception messages from DynamoDB/SNS (they can contain table keys). Only the error code is
  logged, and the API returns only `"Internal server error"`.
- AWS credentials or secrets (`QR_SECRET` is read from the environment and never printed).

### Useful CloudWatch Logs Insights queries

Log groups: `/aws/lambda/approval_handler`, `/aws/lambda/booking_handler`.

```
# All errors in the selected time range
fields @timestamp, @message
| filter @message like /"event": "unhandled_error"/
| sort @timestamp desc

# Decisions per status
filter @message like /"event": "booking_decided"/
| parse @message '"status": "*"' as status
| stats count() by status

# Unauthorized approval attempts
filter @message like /"event": "forbidden"/
| stats count() by bin(1h)
```

## 2. Metrics to watch

| Service | Metric (namespace) | Why |
|---|---|---|
| Lambda | `Errors`, `Throttles`, `Duration` (AWS/Lambda) for each handler | crashes, throttling, slow DynamoDB calls |
| Lambda | `Invocations` (AWS/Lambda) | traffic, sanity check after deployment |
| Step Functions | `ExecutionsFailed`, `ExecutionsTimedOut`, `ExecutionsSucceeded` (AWS/States), dimension `StateMachineArn` = EquipmentBookingApproval | failed approvals |
| SNS | `NumberOfNotificationsFailed`, `NumberOfMessagesPublished` (AWS/SNS), topic BookingNotifications | emails not delivered |
| DynamoDB | `ThrottledRequests`, `SystemErrors` (AWS/DynamoDB) for Bookings, BookingSlots, Users | root cause of `unhandled_error` |

Note: a Step Functions execution that ends in `BookingNotFound`, `AlreadyProcessed`,
`InvalidInput` or `NotAuthorized` is counted in `ExecutionsFailed`, but it is an expected
business result, not a system fault. `NotificationFailed` and `HandlerError` are system faults.

## 3. Reading the Step Functions execution history

1. Console → **Step Functions** → **State machines** → `EquipmentBookingApproval`.
2. Open the **Executions** tab. Filter by **Status** (Succeeded / Failed).
3. Click an execution:
   - **Graph view**: the green path shows which states ran. A red state is where it stopped.
   - **Execution input / output**: the JSON that was sent (bookingId, action, approverId).
   - **Events** (execution event history): `TaskStateEntered`, `TaskSucceeded`,
     `LambdaFunctionFailed`, `ExecutionFailed`. The `ExecutionFailed` event shows
     `error` and `cause` (for example `NotAuthorized`, `NotificationFailed`).
4. In the ApproveBooking / RejectBooking step, the output `$.approval.statusCode` shows what
   `approval_handler` returned (200, 400, 403, 404, 409). The **Log group** link opens the
   Lambda log for that call.

How to read a failed execution:

| Fail state | Meaning | What to check |
|---|---|---|
| InvalidInput | input JSON missing bookingId / approverId or wrong action | the execution input |
| NotAuthorized | approverId is not an ACTIVE LECTURER/ADMIN | the Users table |
| BookingNotFound | wrong bookingId | the Bookings table |
| AlreadyProcessed | booking was not PENDING, or a slot belongs to another booking | booking status, BookingSlots |
| HandlerError | Lambda crashed or returned 500 | `unhandled_error` lines in the approval_handler log |
| NotificationFailed | decision saved, email not sent | SNS topic, `NumberOfNotificationsFailed` |

## 4. Proposed CloudWatch alarms

| Alarm name | Metric | Condition | Period |
|---|---|---|---|
| approval-handler-errors | AWS/Lambda `Errors`, FunctionName=approval_handler | Sum ≥ 1 | 5 min |
| booking-handler-errors | AWS/Lambda `Errors`, FunctionName=booking_handler | Sum ≥ 1 | 5 min |
| lambda-throttles | AWS/Lambda `Throttles` (both handlers) | Sum ≥ 1 | 5 min |
| approval-workflow-failed | AWS/States `ExecutionsFailed`, EquipmentBookingApproval | Sum ≥ 3 | 5 min |
| sns-notification-failed | AWS/SNS `NumberOfNotificationsFailed`, BookingNotifications | Sum ≥ 1 | 5 min |
| approval-handler-unhandled-error | Metric filter on `/aws/lambda/approval_handler`, pattern `"unhandled_error"` | Sum ≥ 1 | 5 min |

Alarm action: send to the existing SNS topic `BookingNotifications` (or a separate admin topic).

Note: `approval_handler` catches its own exceptions and returns 500, so the Lambda `Errors`
metric does not count them. The metric filter alarm (last row) is what catches
DynamoDB/SNS failures inside the handler.

How to create a metric filter (console): CloudWatch → **Log groups** →
`/aws/lambda/approval_handler` → **Metric filters** → **Create metric filter** →
pattern `"unhandled_error"` → namespace `EquipmentBooking`, metric name `UnhandledErrors`,
value `1` → then create an alarm on that metric.

## 5. Deployment notes for Week 4 code

- `approval_handler`: new environment variable `USERS_TABLE` (default `Users`) and an optional
  `LOG_LEVEL`; the execution role needs `dynamodb:GetItem` on the Users table (LabRole has it).
- The approval workflow input now requires `approverId`; sample inputs are in
  `step-functions/samples/`.
- QR helper (`backend/report_utils/qr_report.py`) needs `QR_SECRET` set as a Lambda
  environment variable when it is deployed.
