# Sample inputs for EquipmentBookingApproval

Use these files in **Step Functions → EquipmentBookingApproval → Start execution → Input**.
Replace the `PASTE_...` values before starting an execution:

- `PASTE_PENDING_BOOKING_ID`: `bookingId` of a booking whose status is `PENDING` (DynamoDB → Bookings).
- `PASTE_ALREADY_APPROVED_BOOKING_ID`: `bookingId` of a booking that is already `APPROVED` or `REJECTED`.
- `PASTE_LECTURER_OR_ADMIN_USER_ID`: `userId` in the **Users** table with `role` = `LECTURER` or `ADMIN` and `status` = `ACTIVE`.
- `PASTE_STUDENT_USER_ID`: `userId` in the **Users** table with `role` = `STUDENT`.

| File | Expected result | Email sent? |
|---|---|---|
| 01-approve.json | Succeeded at `BookingApproved`, booking becomes `APPROVED` | Yes, "Booking Approved" |
| 02-reject.json | Succeeded at `BookingRejected`, booking becomes `REJECTED`, slots released | Yes, "Booking Rejected" |
| 03-already-processed.json | Failed: `AlreadyProcessed` | No |
| 04-not-found.json | Failed: `BookingNotFound` | No |
| 05-not-authorized.json | Failed: `NotAuthorized`, booking stays `PENDING` | No |
| 06-invalid-action.json | Failed: `InvalidInput` (Lambda is not called) | No |
| 07-missing-approver.json | Failed: `InvalidInput` (Lambda is not called) | No |

Note: `approval_handler` reads the `Users` table (env var `USERS_TABLE`, default `Users`),
so its role needs `dynamodb:GetItem` on that table (LabRole already has it).
