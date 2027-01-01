# 1. WHAT WAS ACCOMPLISHED IN WEEK 3

### Project Information
* **Course:** Cloud Computing
* **Project:** Equipment and Laboratory Booking System
* **Team members:** Cao Đỗ Trí Dũng (24110083) – 10.0 hours; Nguyễn Công Đại Lộc (24110106) – 11.0 hours
* **Instructor:** Huỳnh Xuân Phụng
* **Period:** 19/12/2026 – 25/12/2026
* **Environment:** AWS Academy Learner Lab, region `us-east-1`, IAM role `LabRole`
* **Public GitHub repository:** https://github.com/TriDung2802/Cloud_Computing/tree/main/Equipment-Laboratory-Booking
* **Branches:** `main`, `feature/week3-frontend-s3`, `feature/week3-sns-workflow` (also integrated the existing `feature/week2-approval-workflow`)
* **Commits in Week 3:**
  * `Commits (feature/week3-frontend-s3)` – Frontend implementation, S3 static website deployment, and Week 3 evidence.
  * `Commits (feature/week3-sns-workflow)` – SNS integration and approval workflow updates.
  * `Commits (main)` – Integrated Week 3 changes and evidence.

### Key Technical Milestones
* **Frontend Development:** Completed the booking system frontend using HTML, CSS, and JavaScript, including resource listing, resource details, and booking submission. Improved the booking form with start date, start hour, and duration options of 1, 2, or 3 hours. Implemented frontend validation to calculate the end time and prevent invalid booking durations.
* **API Gateway Integration:** Connected the frontend to the three existing API Gateway endpoints: `GET /resources`, `GET /resources/{id}`, and `POST /bookings`. Verified resource listing, resource details, and booking submission through the deployed website.
* **Lambda Booking Validation:** Updated `booking_handler` to validate booking start times, operating hours (07:00–17:00), future booking times, and permitted durations of 1, 2, or 3 hours. Tested valid and invalid booking requests, including a valid 14:00–17:00 booking (HTTP 201) and an invalid 15:00–18:00 booking (HTTP 400).
* **Amazon S3 Static Website Hosting:** Created frontend bucket `equipment-booking-frontend-24110083-01`, enabled static website hosting, configured `index.html`, uploaded frontend files, and configured public read access for website assets. Successfully accessed and tested the deployed website. The separate assets bucket remained private with Block Public Access enabled.
* **AWS Step Functions and Amazon SNS:** Reviewed and verified the `EquipmentBookingApproval` state machine. Integrated Amazon SNS topic `BookingNotifications` into the approval workflow to send email notifications for both `APPROVED` and `REJECTED` outcomes. Updated the workflow JSON definition and related documentation. Successfully executed both approval and rejection workflows on AWS and verified the corresponding emails.
* **DynamoDB Verification:** Checked booking records and booking slot statuses after approval and rejection. Verified that `APPROVE` updates booking status to `APPROVED`, while `REJECT` updates it to `REJECTED`.
* **Automated Testing:** Installed the development dependencies and ran `python -m pytest tests/ -v`. All 27 automated tests passed (13 tests for `approval_handler` and 14 tests for the state machine), using `pytest` and `moto` for local testing.
* **System Integration Testing:** Tested the booking flow from Frontend → API Gateway → Lambda → DynamoDB and the approval flow from booking → Step Functions → SNS → email notification. Captured 12 screenshots as Week 3 evidence.
* **GitHub Version Control:** Organized source code, documentation, and evidence throughout the week. Integrated `feature/week3-sns-workflow` into `feature/week3-frontend-s3`, then merged the completed Week 3 branch into `main`. Pushed the updated `main` branch to GitHub.

### Evidence links:
* Frontend source code: Frontend directory
* API Gateway integration: Frontend API implementation
* Booking validation: Booking Lambda handler
* S3 deployment and system testing: Week 3 evidence folder
* Approval workflow: Workflow JSON
* SNS approval/rejection: Week 3 execution and email screenshots
* Automated tests: Tests directory
* GitHub version control: Commits (`main`), commits (`feature/week3-frontend-s3`), commits (`feature/week3-sns-workflow`)

---

# 2. WEEKLY WORKLOG & EVIDENCE LINKS

### Student 1: Cao Đỗ Trí Dũng – 24110083 (Total: 10.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 19/12 | Completed booking system frontend using HTML, CSS, and JavaScript (resource listing, details, booking submission) | 2.5 | N/A (Frontend) | frontend/ | N/A |
| 20/12 | Integrated frontend with API Gateway through 3 endpoints: `GET /resources`, `GET /resources/{id}`, `POST /bookings` | 1.5 | API Gateway, Lambda, DynamoDB | frontend/js/app.js | N/A |
| 20/12 | Improved booking form (start date, start hour, duration 1/2/3 hours) and implemented frontend validation for end time and invalid durations | 1.5 | N/A (Frontend) | frontend/js/app.js | Prevented invalid booking durations by calculating end time before submission |
| 21/12 | Updated booking Lambda handler to validate booking time, operating hours, and booking duration | 1.0 | Lambda, DynamoDB | booking_handler/lambda_function.py | Enforced operating hours and permitted durations on the backend |
| 22/12 | Created S3 bucket `equipment-booking-frontend-24110083-01`, enabled static website hosting, uploaded frontend files, configured public read access | 1.5 | Amazon S3 | docs/evidence/week3/ | N/A |
| 24/12 | Tested deployed website against API Gateway and backend services; committed and pushed implementation to GitHub | 1.0 | S3, API Gateway, Lambda, GitHub | docs/evidence/week3/ | N/A |
| 24/12 – 25/12 | Organized frontend code, documentation and deployment evidence; committed changes to `feature/week3-frontend-s3` and merged into `main` | 1.0 | GitHub, Amazon S3 | Repository, commits (main), commits (feature/week3-frontend-s3) | Integrated frontend and deployment changes into `main` through branch merging |

### Student 2: Nguyễn Công Đại Lộc – 24110106 (Total: 11.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) | Problems & How Solved |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 19/12 | Reviewed and verified the `EquipmentBookingApproval` Step Functions state machine | 1.5 | Step Functions, Lambda | sns-approve-execution.png, sns-approve-execution (2).png | N/A |
| 20/12 | Integrated Amazon SNS into the approval workflow to send email notifications for `APPROVED` and `REJECTED` outcomes; checked email content and both branches | 2.0 | Step Functions, SNS | docs/evidence/week-03/ | N/A |
| 21/12 | Updated the workflow JSON definition and related documentation | 1.0 | Step Functions, GitHub | approval-workflow.json | N/A |
| 22/12 | Created a Pull Request to integrate `feature/week2-approval-workflow` and rechecked the approval workflow after merging | 1.5 | GitHub, Step Functions | docs/
