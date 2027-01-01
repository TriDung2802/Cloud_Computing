# 1. WHAT WAS ACCOMPLISHED IN WEEK 2

### Project Information
* **Course:** Cloud Computing
* **Project:** Equipment and Laboratory Booking System
* **Team members:** Cao Đỗ Trí Dũng (24110083) – 10.0 hours; Nguyễn Công Đại Lộc (24110106) – 12.0 hours
* **Instructor:** Huỳnh Xuân Phụng
* **Period:** 14/12/2026 – 18/12/2026
* **Environment:** AWS Learner Lab, region us-east-1, IAM role LabRole
* **Public GitHub repository:** https://github.com/TriDung2802/Cloud_Computing/tree/main/Equipment-Laboratory-Booking
* **Branches:** `main`, `feature/week2-api-sns`, `feature/week2-approval-workflow`
* **Commits in Week 2:**
  * `2aba049` – fix: handle URL encoded resource IDs (18/12/2026)
  * `6ce23c6` – Week 2 project structure (feature/week2-api-sns)
  * `77990e8` – Merge pull request #3 from feature/week2-api-sns into main (18/12/2026)
  * `bde076a` – Add approval_handler, approval Step Functions workflow and tests (feature/week2-approval-workflow, 17/12/2026)

### Key Technical Milestones
* **API Gateway:** Created REST API `EquipmentBookingAPI` (stage `dev`) with `GET /resources`, `GET /resources/{id}` and `POST /bookings`, using Lambda proxy integration and CORS (OPTIONS). Endpoint tests: GET returned 200, POST returned 201, and a duplicate booking returned 409 ("This time slot is already booked.").
* **Lambda `resources_handler`:** Updated to handle URL-encoded resource IDs (`%23` → `#`) with `urllib.parse.unquote`, and verified GET detail through API Gateway.
* **Lambda `approval_handler`:** Approve/reject a booking using DynamoDB transactions with conditions. APPROVE changes PENDING → APPROVED. REJECT changes PENDING → REJECTED and releases the slots in `BookingSlots`. Returns 200 / 400 / 404 / 409 / 500.
* **AWS Step Functions:** State machine `approval-workflow` (Standard, JSONPath) with Choice validation, Task states with Retry, and terminal states `BookingApproved`, `BookingRejected`, `InvalidInput`, `BookingNotFound`, `AlreadyProcessed`, `HandlerError`.
* **Testing:** 25 automated tests pass (moto): 13 for `approval_handler`, 1 end-to-end, 11 for the state machine. 5 live executions on AWS: reject → BookingRejected; non-existent booking → BookingNotFound; re-run → AlreadyProcessed; re-book the released slot → 201; approve → BookingApproved.
* **Amazon SNS:** Created topic `BookingNotifications`, confirmed the email subscription and tested email delivery.
* **Monitoring:** Reviewed CloudWatch logs of `resources_handler`, `booking_handler`, `approval_handler` and SNS metrics. API Gateway execution logging could not be enabled in Learner Lab (no account-level CloudWatch Logs role).
* **GitHub:** Organized code, docs and evidence; committed to `feature/week2-api-sns` and merged into `main` via Pull Request. Approval workflow work is on `feature/week2-approval-workflow`.

**Evidence links:**
* API Gateway: README
* API tests: evidence folder
* SNS: README
* CloudWatch: README
* Approval workflow: approval_handler, state machine, docs, tests

---

# 2. WEEKLY WORKLOG & EVIDENCE LINKS

### Student 1: Cao Đỗ Trí Dũng – 24110083 (Total: 10.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 14/12/2026 | Updated `resources_handler` to handle URL-encoded IDs with `urllib.parse.unquote`; verified GET detail through API Gateway | 1.0 | Lambda, API Gateway, DynamoDB | `lambda_function.py` | API Gateway encoded `#` as `%23`; decoded the path parameter before querying DynamoDB |
| 14/12–15/12/2026 | Created API `EquipmentBookingAPI`: GET /resources, GET /resources/{id}, POST /bookings, Lambda proxy integration, CORS OPTIONS, stage `dev` | 2.0 | API Gateway, Lambda | `api-gateway/README.md` | API Gateway execution logging could not be enabled (no account-level CloudWatch Logs role in Learner Lab); used Lambda logs instead |
| 15/12/2026 | Tested endpoints: GET 200/200, POST 201, duplicate booking 409 ("This time slot is already booked.") | 1.5 | API Gateway, Lambda, DynamoDB | api-testing: `get-resource-detail`, `get-resources`, `post-conflict`, `post-success` | N/A |
| 15/12/2026 | Created SNS topic `BookingNotifications`, confirmed email subscription, tested email delivery | 1.5 | SNS | `sns/README.md`, `SNS.png` | N/A |
| 16/12/2026 | Coordinated and tested SNS notification integration with the booking approval workflow; verified email notifications for approval and rejection outcomes | 1.0 | SNS, Step Functions | `sns/README.md` | N/A |
| 17/12/2026 | Monitored Lambda logs (`resources_handler`, `booking_handler`, `approval_handler`) and SNS CloudWatch metrics | 1.0 | CloudWatch, Lambda, SNS | `cloudwatch/README.md`, `cloudwatch-log.png`, `metrics-graph.png` | API Gateway execution logs unavailable (missing logging role); Lambda logs and SNS metrics were used instead |
| 18/12/2026 | Organized code, docs and evidence; committed to `feature/week2-api-sns` and merged into `main` via Pull Request #3 | 2.0 | GitHub | Repository, commits (main), commits (feature/week2-api-sns) | Used a PR to merge; the feature branch was kept |

### Student 2: Nguyễn Công Đại Lộc – 24110106 (Total: 12.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 14/12/2026 | Wrote `approval_handler` Lambda: approve/reject a booking with DynamoDB transactions and conditional writes; reject releases the slots; returns 200/400/404/409/500 | 3.0 | Lambda, DynamoDB | `approval_handler/lambda_function.py` | Reject must be atomic: used one `TransactWriteItems` (booking → REJECTED with condition status=PENDING, delete slots with condition `attribute_not_exists(resourceId) OR bookingId=:bid`) |
| 15/12/2026 | Designed and created Step Functions state machine `approval-workflow` (Standard, JSONPath): ValidateInput (Choice), ApproveBooking/RejectBooking (Task + Retry), result checks, terminal states | 3.0 | Step Functions, Lambda | `approval-workflow.json`, `approval-workflow.md` | Mapped handler status codes (404/409/400) to dedicated end states instead of a generic failure |
| 16/12/2026 | Wrote 25 automated tests (moto 5.2.7): 13 `approval_handler`, 1 end-to-end, 11 state machine (ASL simulator); all pass | 2.5 | DynamoDB (moto), Lambda | `tests/` | Step Functions cannot be run offline, so a small ASL simulator was written to test the state machine logic |
| 17/12/2026 | Live testing on AWS: 5 executions (reject, booking not found, already processed, re-book released slot → 201, approve) and checked the Bookings table (1 APPROVED, 1 REJECTED) | 2.5 | Step Functions, Lambda, DynamoDB | step-functions evidence | Learner Lab account is shared and owned by Dũng, so live tests ran in Lộc's own Learner Lab account (us-east-1) |
| 17/12/2026 | Committed and pushed to `feature/week2-approval-workflow` (`bde076a`) | 1.0 | GitHub | commit `bde076a`, branch | N/A |

---

# 3. NEXT WEEK TASKS (WEEK 3)

1. **Frontend:** Build a simple interface (HTML/CSS/JS) that calls `GET /resources`, `GET /resources/{id}` and `POST /bookings` through API Gateway.
2. **Deploy frontend:** Host the frontend on S3 static website hosting.
3. **SNS notifications:** Send notifications on approve/reject results; evaluate return reminders.
4. **QR codes & reports:** Store QR codes in S3 (`qr-codes/`) integrated with DynamoDB; add usage reports/exports.
5. **Security:** Use LabRole, keep S3 private, configure CORS, validate requests, and apply Student / Lecturer / Admin access control.
6. **Monitoring & IaC:** Set up CloudWatch monitoring/alarms and explore Infrastructure as Code.
7. **Integration tests & GitHub:** Run integration tests, update the repo on branch `feature/week3-integration`, and open a Pull Request to `main`.
