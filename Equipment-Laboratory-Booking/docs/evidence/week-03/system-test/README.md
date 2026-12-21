# System Testing – Week 3

## 1. Testing Environment

| Property | Value |
|---|---|
| API | EquipmentBookingAPI (stage `dev`) |
| Base URL | `https://cqf03ogl67.execute-api.us-east-1.amazonaws.com/dev` |
| State Machine | EquipmentBookingApproval |
| SNS Topic | BookingNotifications |
| Testing Method | Browser and JavaScript Fetch API (no frontend in the repository yet) |

## 2. End-to-End Flow

API Gateway → Lambda (`booking_handler`) → DynamoDB → Step Functions (`approval_handler`) → DynamoDB → SNS email

## 3. Test Cases

| # | Step | Request / Action | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | List resources | `GET /resources` | 200, list of resources | Pending |
| 2 | Resource detail | `GET /resources/EQUIPMENT%23EQ001` | 200, resource detail | Pending |
| 3 | Create booking A | `POST /bookings` with a free future time window | 201, status PENDING, slots reserved in BookingSlots | Pending |
| 4 | Duplicate booking | Same `POST /bookings` again | 409 "This time slot is already booked" | Pending |
| 5 | Approve booking A | Start execution `{ "bookingId": "<A>", "action": "APPROVE", "approverId": "L01" }` | BookingApproved, email "Booking Approved", Bookings.status = APPROVED, slots kept | Pending |
| 6 | Create booking B | `POST /bookings` with another free window | 201 | Pending |
| 7 | Reject booking B | Start execution `{ "bookingId": "<B>", "action": "REJECT", "reason": "Test" }` | BookingRejected, email "Booking Rejected", Bookings.status = REJECTED, B's slots deleted | Pending |
| 8 | Re-book B's window | `POST /bookings` with B's window | 201 (slots were released) | Pending |
| 9 | Re-run on booking A | Start execution APPROVE on A again | AlreadyProcessed, no email | Pending |

Example `POST /bookings` body:

```json
{
  "studentId": "S1",
  "resourceId": "EQUIPMENT#EQ001",
  "startTime": "2030-02-01T08:00:00+07:00",
  "endTime": "2030-02-01T10:00:00+07:00"
}
```

## 4. Bugs Found and Fixes

| # | Problem | Fix | Status |
|---|---|---|---|
| – | – | – | – |

## 5. Conclusion

To be completed after the tests are run.
