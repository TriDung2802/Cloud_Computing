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

### 6.1 Deployed version on AWS (24/12)

The `EquipmentBookingApproval` state machine currently deployed in the team account (246633795401) was updated by Cao Do Tri Dung on 24/12 with a simpler SNS flow:

`ProcessApproval` (Lambda) → `CheckDecision` (Choice on `$.approvalResult.status`) → `SendApprovedNotification` / `SendRejectedNotification` (SNS Publish) or `UnknownDecision` (Fail)

| Test Case | Execution | Result | Evidence |
|---|---|---|---|
| Approve `SNS-TEST-APPROVE-001` | `7af9e3fc-6821-4a68-8dd9-22e1d6a5b547` | Passed – Succeeded, email "Booking SNS-TEST-APPROVE-001 has been APPROVED.", Bookings status APPROVED | [execution](../../../docs/evidence/week3/sns-approve-execution%20(2).png), [input/output](../../../docs/evidence/week3/sns-approve-execution.png), [email](../../../docs/evidence/week3/sns-approve-email.png) |
| Reject `SNS-TEST-REJECT-001` | `1553e9ca-c14d-4c31-b13a-7f89d6920699` | Passed – email "Booking Rejected" / "Booking SNS-TEST-REJECT-001 has been REJECTED.", Bookings status REJECTED | [input/output](../../../docs/evidence/week3/sns-reject-execution%20.png), [email](../../../docs/evidence/week3/sns-reject-email.png), [DynamoDB](../../../docs/evidence/week3/dynamodb-approve%20and%20reject.png) |

Both test bookings were created directly in DynamoDB, not through the frontend. Slot release on rejection is not shown in this evidence.

### 6.2 Repository version (`step-functions/approval-workflow.json`)

| Test Case | Expected Result | Actual Result |
|---|---|---|
| Approve a PENDING booking | ... → NotifyApproved → BookingApproved + "Booking Approved" email with resource, time and student | Pending (not deployed yet) |
| Reject a PENDING booking | ... → NotifyRejected → BookingRejected + "Booking Rejected" email, slots deleted | Pending (not deployed yet) |
| Re-run on a processed booking | AlreadyProcessed, no email | Pending (not deployed yet) |
| Non-existent bookingId | BookingNotFound, no email | Pending (not deployed yet) |
| Automated tests (moto + ASL simulator) | All pass | Passed (27/27) |

### 6.3 Difference between the two versions

| | Deployed version | Repository version |
|---|---|---|
| Input check before Lambda | No | ValidateInput |
| 404 / 409 from approval_handler | Not handled separately (UnknownDecision) | BookingNotFound / AlreadyProcessed, no email |
| Email content | Booking ID and decision | Booking ID, resource, time window, student ID and decision |
| SNS failure | Execution fails at the SNS step | Retry, then NotificationFailed |

Next step: deploy the repository version to `EquipmentBookingApproval` and re-run the tests in Section 6.2 with bookings created through the frontend.

## 7. Notes

- Emails go to the mailbox subscribed to `BookingNotifications`; they are not yet sent to each student's own email address.
- Executions are started manually from the console (or by the tester); `booking_handler` does not start the workflow automatically yet.
