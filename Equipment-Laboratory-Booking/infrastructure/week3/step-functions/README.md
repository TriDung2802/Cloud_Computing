# Step Functions + SNS Integration – Week 3

## 1. State Machine Information

| Property | Value |
|---|---|
| State Machine Name | EquipmentBookingApproval |
| Definition File | `step-functions/approval-workflow.json` |
| Type | Standard |
| Query Language | JSONPath |
| Region | us-east-1 |
| Execution Role | LabRole |

## 2. Integrated Services

| Step | Service | Integration |
|---|---|---|
| ApproveBooking / RejectBooking | AWS Lambda (`approval_handler`) | `arn:aws:states:::lambda:invoke` |
| NotifyApproved / NotifyRejected | Amazon SNS (`BookingNotifications`) | `arn:aws:states:::sns:publish` |

SNS Topic ARN used in the definition:

`arn:aws:sns:us-east-1:246633795401:BookingNotifications`

## 3. Workflow Paths

| Input `action` | approval_handler result | Path | Email |
|---|---|---|---|
| APPROVE | 200 | ValidateInput → ApproveBooking → CheckApproveResult → NotifyApproved → BookingApproved | Booking Approved |
| REJECT | 200 | ValidateInput → RejectBooking → CheckRejectResult → NotifyRejected → BookingRejected | Booking Rejected |
| APPROVE / REJECT | 404 | … → BookingNotFound (Fail) | None |
| APPROVE / REJECT | 409 | … → AlreadyProcessed (Fail) | None |
| Missing / invalid input | – | ValidateInput → InvalidInput (Fail) | None |
| Any | Lambda error / other code | … → HandlerError (Fail) | None |
| APPROVE / REJECT | 200, SNS publish fails | … → NotificationFailed (Fail) | None (decision is still saved) |

## 4. Email Content

| Decision | Subject | Message |
|---|---|---|
| APPROVED | Booking Approved | Booking `<bookingId>` for resource `<resourceId>` (`<startTime>` to `<endTime>` UTC), requested by student `<studentId>`, has been APPROVED. |
| REJECTED | Booking Rejected | Booking `<bookingId>` for resource `<resourceId>` (`<startTime>` to `<endTime>` UTC), requested by student `<studentId>`, has been REJECTED and its time slots have been released. |

## 5. Deployment Steps

1. Open Step Functions → `EquipmentBookingApproval` → **Edit** → **Code**.
2. Replace the definition with `step-functions/approval-workflow.json` and click **Save**.
3. Confirm the execution role is `LabRole` (needs `lambda:InvokeFunction` and `sns:Publish`).

## 6. Testing Results

| Test Case | Expected Result | Actual Result |
|---|---|---|
| Approve a PENDING booking | BookingApproved + "Booking Approved" email | Pending |
| Reject a PENDING booking | BookingRejected + "Booking Rejected" email, slots deleted | Pending |
| Re-run on a processed booking | AlreadyProcessed, no email | Pending |
| Non-existent bookingId | BookingNotFound, no email | Pending |
| Automated tests (moto + ASL simulator) | All pass | Passed (27/27) |

## 7. Notes

- Emails go to the mailbox subscribed to `BookingNotifications`; they are not yet sent to each student's own email address.
- Executions are started manually from the console (or by the tester); `booking_handler` does not start the workflow automatically yet.
