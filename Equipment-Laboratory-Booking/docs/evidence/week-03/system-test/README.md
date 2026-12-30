# System Testing – Week 3

## 1. Testing Environment

| Property | Value |
|---|---|
| Frontend | `frontend/index.html` from branch `feature/week3-frontend-s3` (hosted page or opened locally) |
| API | EquipmentBookingAPI (stage `dev`) |
| Base URL | `https://cqf03ogl67.execute-api.us-east-1.amazonaws.com/dev` |
| State Machine | EquipmentBookingApproval |
| SNS Topic | BookingNotifications |
| Region | us-east-1 |

## 2. End-to-End Flow

Frontend → API Gateway → Lambda (`resources_handler`, `booking_handler`) → DynamoDB → Step Functions (`approval_handler`) → DynamoDB → SNS email

The frontend covers viewing resources and creating bookings. It has no approval screen yet, so approval and rejection are started from the Step Functions console.

## 3. Booking Rules (current `booking_handler`)

| Rule | Value |
|---|---|
| Opening hours (Vietnam time) | Start 07:00–16:00, end no later than 17:00, same day |
| Duration | 1, 2 or 3 hours |
| Start time | On the hour, in the future |

## 4. Test Cases

### 4.1 Frontend → API Gateway → Lambda → DynamoDB

| # | Action on the frontend | Expected Result | Actual Result |
|---|---|---|---|
| 1 | Open the page | Resource list is shown (`GET /resources` 200) | Pending |
| 2 | Select a resource | Resource details are shown (`GET /resources/{id}` 200) | Pending |
| 3 | Submit booking A: free day, start 08:00, 2 hours | Success message; Bookings has A with status PENDING; BookingSlots has 2 slots for A | Pending |
| 4 | Submit the same booking again | Error message "This time slot is already booked" (409); no new item in Bookings | Pending |
| 5 | Submit booking B: another free window, 1 hour | Success message; B is PENDING | Pending |
| 6 | Send a booking outside opening hours (e.g. 06:00) through the API | 400 "Start time must be between 07:00 and 16:00"; nothing written | Pending |

### 4.2 Approval workflow → DynamoDB → SNS

| # | Action | Expected Result | Actual Result |
|---|---|---|---|
| 7 | Start execution `{ "bookingId": "<A>", "action": "APPROVE", "approverId": "L01" }` | Path ends in NotifyApproved → BookingApproved; email "Booking Approved"; Bookings A = APPROVED; A's slots kept | Pending |
| 8 | Start execution `{ "bookingId": "<B>", "action": "REJECT", "approverId": "L01", "reason": "Test" }` | Path ends in NotifyRejected → BookingRejected; email "Booking Rejected"; Bookings B = REJECTED; B's slot deleted | Pending |
| 9 | Re-book B's window on the frontend | Success message (slot was released) | Pending |
| 10 | Start execution APPROVE on A again | AlreadyProcessed (Failed); no new email | Pending |
| 11 | Start execution with `"bookingId": "does-not-exist"` | BookingNotFound (Failed); no email | Pending |

## 5. Evidence

Save screenshots in this folder:

| File | Test case |
|---|---|
| `01-frontend-resources.png` | 1–2 |
| `02-frontend-booking-success.png` | 3 |
| `03-frontend-booking-conflict.png` | 4 |
| `04-api-outside-hours-400.png` | 6 |
| `05-dynamodb-pending.png` | 3, 5 |
| `06-execution-approve.png` + `07-email-approved.png` | 7 |
| `08-execution-reject.png` + `09-email-rejected.png` | 8 |
| `10-frontend-rebook-success.png` | 9 |
| `11-execution-already-processed.png` | 10 |
| `12-dynamodb-final.png` | 7–9 (Bookings and BookingSlots) |

## 6. Bugs Found and Fixes

| # | Problem | Fix | Status |
|---|---|---|---|
| 1 | 25/12: the frontend showed "Failed to fetch" and `GET /resources` returned 500 `{"message": "Internal server error"}` from `resources_handler` (the Lambda could not read DynamoDB). Suspected cause: the Learner Lab session of the account hosting the system was not running. | Start the Learner Lab session, then re-test. Re-tested 30-12 after the lab was started: `GET /resources` returned 200 with 2 resources, so the cause was the stopped lab session | Fixed (30-12) |

## 7. Compatibility Check

`booking_handler` on `feature/week3-frontend-s3` still stores `startTime` / `endTime` as UTC strings (`YYYY-MM-DDTHH:MM:SSZ`) and creates one BookingSlots item per hour. `approval_handler` rebuilds the slots the same way, so rejection still releases the correct slots.

## 8. Conclusion

To be completed after the tests are run.
