# 1. WHAT WAS ACCOMPLISHED IN WEEK 1

All core tasks for Week 1 of the **Equipment and Laboratory Booking System** project were successfully implemented, tested, and documented on the **AWS Academy Learner Lab** environment and our shared GitHub repository:

### Project Information
* **Course / Class:** Cloud Computing
* **Project Title:** Equipment and Laboratory Booking System
* **Team Members:**
  * Cao Đỗ Trí Dũng – `24110083` (10.0 hours)
  * Nguyễn Công Đại Lộc – `24110106` (8.0 hours)
* **Instructor:** Huỳnh Xuân Phụng
* **Period:** `04/12/2026 - 11/12/2026`
* **GitHub Repository (public):** https://github.com/TriDung2802/Cloud_Computing
* **Commits in the Week 1 window (04/12 – 11/12/2026):**
  * `10/12` `b8c0b53` – Lambda code (`resources_handler`, `booking_handler`)
  * `11/12` `8ddaf33` – Technical documentation (4 files in `docs/`)
  * `11/12` `8809e3b` – Week 1 documentation completed
  * `11/12` `9f12571` – `architecture.md` updated (merged to `main`)

### Key Technical Milestones
1. **AWS Environment & IAM Setup:**
   * Configured AWS Academy Learner Lab in region `us-east-1` using the default `LabRole` execution role.
   * Standardized resource tagging across all deployed services (`Project=Equipment-Laboratory-Booking`, `Owner=<student_ID>`).
2. **Amazon S3 Private Storage:**
   * Created private bucket `equipment-booking-assets-24110083-01` with **Block Public Access** enabled and **SSE-S3** default encryption.
   * Structured internal folders: `qr-codes/`, `reports/`, and `exports/`.
3. **Amazon DynamoDB Database Design & Deployment:**
   * Provisioned 4 tables in **On-demand** capacity mode: `Users`, `Resources`, `Bookings`, and `BookingSlots` (composite key `resourceId` + `slotStart`).
   * Configured Global Secondary Indexes (`StudentIndex` and `StatusIndex`) on `Bookings` and populated sample resource items.
4. **AWS Lambda Backend Functions (Python):**
   * `resources_handler`: Implemented `GET` endpoints for listing all resources and retrieving resource details by ID.
   * `booking_handler`: Implemented input/time validation, 1-hour slot splitting, UUID generation, and atomic booking via `transact_write_items` (verified `201 Created` for valid requests and `409 Conflict` for duplicate slots).
5. **Architecture Design, Documentation & Local Testing:**
   * Designed overall 6-service system architecture (`S3`, `DynamoDB`, `Lambda`, `API Gateway`, `Step Functions`, `SNS`) and documented technical specifications in `docs/`.
   * Executed 8 local unit test cases using mocked DynamoDB (`moto`) and documented edge-case findings for Week 2 improvements.

---

# 2. WEEKLY WORKLOG & EVIDENCE LINKS

### Student 1: Cao Đỗ Trí Dũng – `24110083` (Total: 10.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `04/12` | Set up AWS Academy Learner Lab (`us-east-1`); verified `LabRole` execution role; defined tagging plan (`Project=Equipment-Laboratory-Booking`, `Owner=24110083`). | 1.0 | Learner Lab, IAM `LabRole`, Tags | `01-iam-labrole.png` | No issues encountered. |
| `04/12` | Created private S3 bucket `equipment-booking-assets-24110083-01` (Block Public Access ON, SSE-S3, folders `qr-codes/`, `reports/`, `exports/`) and verified tags. | 1.0 | Amazon S3 | `02-s3-bucket-folders.png` ; `03-s3-bucket-tags.png` | No issues encountered. |
| `06/12` | Created 4 DynamoDB tables (`Users`, `Resources`, `Bookings`, `BookingSlots`) in On-demand mode with GSIs (`StudentIndex`, `StatusIndex`) and 2 sample resources. | 2.0 | Amazon DynamoDB | `database-design.md` | Verified table structures, primary keys, and GSIs. |
| `07/12` | Built and tested Lambda `resources_handler` (Python, env `RESOURCES_TABLE`, `LabRole`): `GET` list and `GET` detail by ID. | 1.5 | Lambda, DynamoDB | `resources_handler/lambda_function.py` | No blocking issues; tested `GET` endpoints successfully. |
| `07/12` | Built and tested Lambda `booking_handler` (Python, 3 env vars, `LabRole`): validation, 1-hour slot splitting, UUID `bookingId`, DynamoDB transaction (`201` / `409`). | 2.5 | Lambda, DynamoDB (`transact_write_items`) | `booking_handler/lambda_function.py` | Found duplicate booking issue; added slot availability checks and transaction conditions (`409`). |
| `10/12` | Designed overall 6-service architecture (`S3`, `DynamoDB`, `Lambda`, `API Gateway`, `Step Functions`, `SNS`); documented view-resources and booking flows. | 1.0 | System Design | `architecture.md` | No issues encountered. |
| `10/12` | Set up shared GitHub repo (branch + Pull Request workflow); pushed Lambda source files and `docs/`. | 1.0 | GitHub | Repo ; Commits (main) ; Commits (feature) | No issues encountered. |

### Student 2: Nguyễn Công Đại Lộc – `24110106` (Total: 8.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `08/12` | Researched 6 AWS services (`S3`, `DynamoDB`, `Lambda`, `API Gateway`, `Step Functions`, `SNS`); wrote `aws-services.md` with service summary and request flow. | 2.5 | S3, DynamoDB, Lambda, API Gateway, Step Functions, SNS | `aws-services.md` | Separated deployed services from planned Week 2 services. |
| `08/12` | Reviewed `architecture.md`: components, workflows, deployment-status table; documented known gaps (auth, slot release on cancel, URL-encoded IDs, CORS). | 1.5 | Design Review | `architecture.md` | Known gaps recorded for later weeks. |
| `09/12` | Analysed database design: 4 table schemas, 2 GSIs, 1-hour slot mechanism, `attribute_not_exists` concurrency control, and 100-item transaction limit. | 1.5 | Amazon DynamoDB | `database-design.md` | Found bookings > 99 hours fail (`500`) due to DynamoDB's 100-item transaction limit. |
| `10/12` | Read and explained both Lambda sources (`resources_handler`, `booking_handler`): env vars, validation rules, status codes, transaction handling. | 1.5 | Lambda, DynamoDB | `lambda-explanation.md` | Neither function checks `httpMethod` yet — routing will be handled by API Gateway in Week 2. |
| `10/12` | Ran 8 local test cases (valid, duplicate, overlapping, adjacent, malformed input, 100h, unknown `studentId`, list/404) using mocked DynamoDB (`moto`); wrote 5 improvement notes. | 1.0 | Local Testing (`moto`) | `04-moto-local-tests.png` | Malformed input and 100h booking return `500` instead of `400`; unknown `studentId` accepted. Fixes planned for Week 2. |

---

# 3. NEXT WEEK TASKS (WEEK 2 PLAN)

1. **Integrate API Gateway with AWS Lambda:**
   * Create a REST API with Amazon API Gateway and connect it to `resources_handler` and `booking_handler`.
   * Configure HTTP methods and routes (`GET`, `POST`), deploy the API, and test endpoints.
2. **Build the Booking Approval Function:**
   * Build Lambda `approval_handler` to approve or reject booking requests (`APPROVED` / `REJECTED`), validate request status, and release reserved slots upon rejection.
3. **Build the Approval Workflow with AWS Step Functions:**
   * Create a State Machine integrated with `approval_handler` with branches for `APPROVED` and `REJECTED` states, and test valid/invalid workflows.
4. **Integrate Notifications with Amazon SNS:**
   * Create an SNS Topic with email subscription and connect it to Lambda/Step Functions to send booking approval/rejection alerts.
5. **Test and Complete the AWS Components:**
   * Test each service individually and end-to-end (view resources → book → approve/reject → email notification).
   * Verify DynamoDB data updates, monitor logs via CloudWatch, and update code/documentation/screenshots on GitHub.
