# Week 4 Evidence – Backend (Nguyen Cong Dai Loc)

Branch: `feature/week4-backend`. All results below are from local unit tests
(`python -m pytest tests -v`, Python 3.13.15, pytest 9.2.0, moto 5.2.7, Windows).
DynamoDB is mocked with moto and the state machine is run with `tests/asl_simulator.py`,
so no AWS account is used.

## 1. Work done (by task in Week4.docx)

| Task | Done | Main files |
|---|---|---|
| 1. System integration | Workflow requires `approverId`, new `NotAuthorized` state for 403, 7 sample inputs | `step-functions/approval-workflow.json`, `step-functions/samples/` |
| 2. Booking management | Tests for overlapping bookings, atomic transactions, conditional writes, slots on APPROVE/REJECT | `tests/test_booking_handler.py`, `tests/test_approval_handler.py` |
| 3. QR codes & reports | Signed QR content tied to bookingId (HMAC, key from `QR_SECRET`), report by status / resource / date | `backend/report_utils/qr_report.py`, `tests/test_qr_report.py` |
| 4. Security | Role check (only ACTIVE LECTURER/ADMIN in Users can approve/reject → 403), 400 for malformed booking requests, credential scan | `backend/approval_handler/lambda_function.py`, `backend/booking_handler/lambda_function.py`, `tests/test_security.py` |
| 5. Monitoring | Structured JSON logs without sensitive data, metrics, alarm list, execution-history guide | `docs/monitoring.md`, `tests/test_logging.py` |
| 6. Testing & bug fixing | 27 → 89 tests, all passing | `tests/` |

## 2. Test results

| Step | Commit | Result | Screenshot |
|---|---|---|---|
| Baseline (start of week) | – | 27 passed | – |
| Role check in approval_handler | `b9a11cf` | 31 passed | – |
| Booking conflict / transaction / conditional write tests | `5984fc5` | 49 passed | `03-pytest-booking-conflict.png` |
| Workflow 403 + approverId + sample inputs | `e9b5bf3` | 54 passed | `04-pytest-workflow.png` |
| QR content + report | `4ccf3f6` | 72 passed | `05-pytest-qr-report.png` |
| Logging + DynamoDB error tests | `c77c9cc` | 77 passed | `06-pytest-logging.png` |
| Malformed request fix + credential scan | `7176a69` | 89 passed | `07-pytest-security.png` |

Final run: **89 passed, 0 failed**.

| Test file | Tests | Covers |
|---|---|---|
| test_approval_handler.py | 19 | APPROVE/REJECT, slots, already processed, not found, invalid input, API Gateway format, roles, conditional writes |
| test_booking_handler.py | 22 | create booking, same/partial/adjacent overlap, other resource, resource not found / not available, invalid requests, malformed body |
| test_state_machine.py | 19 | ASL structure, SNS states, all branches incl. NotAuthorized, SNS failure, invalid input, sample inputs |
| test_qr_report.py | 18 | QR build/parse/verify, tampering, secret from env, report aggregation and date filter |
| test_logging.py | 5 | log events, no reason/studentId in logs, DynamoDB error → 500 + error code |
| test_security.py | 6 | no AWS keys, secrets or private keys in `backend/`, `step-functions/`, `frontend/` |

## 3. System test on AWS (deployed)

Not run yet: the Week 4 code is not deployed. The test cases to run after Dũng deploys
`approval_handler`, `booking_handler` and `approval-workflow.json`:

| # | Test | Input | Expected | Actual |
|---|---|---|---|---|
| 1 | Approve by lecturer/admin | `samples/01-approve.json` | Succeeded, email "Booking Approved" | Pending |
| 2 | Reject by lecturer/admin | `samples/02-reject.json` | Succeeded, slots released, email "Booking Rejected" | Pending |
| 3 | Already processed | `samples/03-already-processed.json` | Failed: AlreadyProcessed | Pending |
| 4 | Not found | `samples/04-not-found.json` | Failed: BookingNotFound | Pending |
| 5 | Student tries to approve | `samples/05-not-authorized.json` | Failed: NotAuthorized, booking stays PENDING | Pending |
| 6 | Wrong action | `samples/06-invalid-action.json` | Failed: InvalidInput | Pending |
| 7 | Missing approverId | `samples/07-missing-approver.json` | Failed: InvalidInput | Pending |
| 8 | POST /bookings with body `{not json` | API Gateway | 400 "Request body is not valid JSON" | Pending |
| 9 | CloudWatch log after #1 | `/aws/lambda/approval_handler` | `booking_decided` line, no reason text | Pending |

## 4. Bugs found and fixed this week

| # | Problem | Fix | Status |
|---|---|---|---|
| 1 | `booking_handler` returned 500 for a body that is not JSON or not an object (`{not json`, `[]`) | Return 400; also require `studentId` / `resourceId` to be strings | Fixed (`7176a69`) |
| 2 | Workflow sent 403 from approval_handler to the generic `HandlerError` state | New `NotAuthorized` Fail state | Fixed (`e9b5bf3`) |
| 3 | `print(repr(error))` wrote full DynamoDB error messages to the logs | Log only the error code (`unhandled_error`) | Fixed (`c77c9cc`) |
| 4 | Week 3 / 29-12: frontend showed "Lỗi: HTTP 500", `GET /resources` returned 500 | Cause: the Learner Lab session of the hosting account was stopped. After it was started on 30-12, `GET /resources` returned 200 with 2 resources | Fixed (30-12, no code change) |

## 5. Notes for deployment (for Dũng)

- `approval_handler` now **requires `approverId`**, and that user must exist in the **Users**
  table with `role` = `LECTURER` or `ADMIN` and `status` = `ACTIVE`; otherwise it returns 403.
  New optional environment variables: `USERS_TABLE` (default `Users`), `LOG_LEVEL` (default `INFO`).
- Deploy `step-functions/approval-workflow.json` to EquipmentBookingApproval (adds `NotAuthorized`).
- Monitoring setup and alarm list: `docs/monitoring.md`.
- QR helper is not wired to an API yet; when it is, set `QR_SECRET` on that Lambda.
