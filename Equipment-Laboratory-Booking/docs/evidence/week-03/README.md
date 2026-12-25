# Week 3 Evidence – SNS Workflow and System Testing

Screenshots for Week 3. Save each file with the name below, in this folder, and commit it with git (not "Add files via upload") so the commit history shows the author.

> Evidence already captured by the team on 24–25/12 (frontend on S3, API tests, SNS approve/reject executions and emails, DynamoDB) is in [`../week3/`](../week3/). Those SNS tests ran on the deployed version of the state machine described in `infrastructure/week3/step-functions/README.md` (Section 6.1). The files below are for the repository version and the end-to-end test.

| File | What to capture |
|---|---|
| `01-state-machine-definition.png` | EquipmentBookingApproval graph showing NotifyApproved / NotifyRejected |
| `02-execution-approve.png` | Graph view: ... → NotifyApproved → BookingApproved (Succeeded) |
| `03-email-approved.png` | Inbox: email with subject "Booking Approved" |
| `04-execution-reject.png` | Graph view: ... → NotifyRejected → BookingRejected (Succeeded) |
| `05-email-rejected.png` | Inbox: email with subject "Booking Rejected" |
| `06-execution-already-processed.png` | Graph view: AlreadyProcessed (no email sent) |
| `07-dynamodb-bookings.png` | Bookings table: APPROVED and REJECTED items |
| `08-dynamodb-bookingslots.png` | BookingSlots table: slots of the approved booking remain, rejected ones removed |
| `system-test/*.png` | End-to-end test screenshots (see `system-test/README.md`) |
