# Week 3 Evidence – SNS Workflow and System Testing

Screenshots for Week 3. Save each file with the name below, in this folder, and commit it with git (not "Add files via upload") so the commit history shows the author.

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
