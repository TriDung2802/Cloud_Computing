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
   *
