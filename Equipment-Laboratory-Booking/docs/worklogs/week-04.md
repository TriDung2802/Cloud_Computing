# 1. WHAT WAS ACCOMPLISHED IN WEEK 4

### Project Information
* **Course:** Cloud Computing
* **Project:** Equipment and Laboratory Booking System
* **Team members:** Cao Đỗ Trí Dũng (24110083) – 17.0 hours; Nguyễn Công Đại Lộc (24110106) – 8.0 hours
* **Instructor:** Huỳnh Xuân Phụng
* **Period:** 26/12/2026 – 01/01/2027
* **Environment:** AWS Academy Learner Lab, region `us-east-1`, IAM role `LabRole`
* **Public GitHub repository:** Equipment-Laboratory-Booking
* **Branches:** `main`, `feature/week4-frontend`, `feature/week4-backend`
* **Main branch:** Week 4 frontend and integration work was merged into `main`. The backend testing branch was maintained separately.

### Key Technical Milestones
* **Booking Management:** Implemented booking management functionality to retrieve booking lists and individual booking details. Added the `GET /bookings` and `GET /bookings/{id}` API operations and connected them with the backend Lambda handler. Verified booking information and status retrieval through the application.
* **Approval and Rejection Workflow:** Completed end-to-end verification of booking approval and rejection. Confirmed that booking decisions update the corresponding status and trigger the appropriate notification workflow.
* **QR Code Generation:** Implemented QR code generation for bookings using HMAC-based signing. Generated QR code images and stored them in the private S3 assets bucket under the `qr-codes/` prefix.
* **QR Code Verification:** Implemented and tested QR verification for both valid and invalid cases. Verified that generated QR codes could be checked by the backend verification endpoint.
* **Role-Based Access Demonstration:** Added role-selection and access-control demonstrations for Student, Lecturer, and Admin roles. Verified the different interfaces and available operations for each role. This implementation is a demonstration-level access-control mechanism and should not be described as production-grade authentication.
* **Booking Validation and Error Handling:** Tested duplicate booking requests and invalid booking times. Verified that the backend rejects invalid requests and prevents conflicting booking operations.
* **Automated Testing:** Ran the Week 4 backend test suite on the `feature/week4-backend` branch. All 89 automated tests passed (89/89). The team also performed end-to-end checks of the main booking, approval, rejection, QR generation, and QR verification scenarios.
* **Evidence Collection:** Organized Week 4 implementation, testing, and AWS cleanup screenshots in `docs/evidence/week4/`. The evidence includes booking management, approval and rejection emails, QR code generation and verification, validation cases, role demonstrations, and AWS resource cleanup.
* **AWS Cost Review:** Reviewed the project's AWS usage through AWS Cost Explorer. The selected billing period displayed a total cost of approximately USD 0.00 (shown as `-$0.00` after rounding or adjustments). This result applies only to the selected period and does not mean that all AWS services are always free.
* **AWS Resource Cleanup:** After completing the demonstration recording, performed cleanup of the identified project resources on 01/01/2027. Deleted the project Step Functions state machine, API Gateway API, seven project Lambda functions, four DynamoDB tables, SNS topic, two S3 buckets, and seven related Lambda CloudWatch log groups. Cognito was not included because it was not used by the application. This cleanup covered identified project resources; a complete account-wide resource audit was not performed.
* **GitHub Version Control:** Integrated the Week 4 frontend and project changes into `main`, organized the source code and evidence, and retained the backend testing branch separately. The final repository contains the project implementation and documentation from the four development weeks.

### Evidence Links
* **Week 4 source code and project files:** Equipment-Laboratory-Booking
* **Booking management backend:** `booking_management_handler`
* **Week 4 evidence screenshots:** `docs/evidence/week4`
* **GitHub main branch commits:** Commits (`main`)
* **Week 4 frontend branch:** `feature/week4-frontend`
* **Week 4 backend testing branch:** `feature/week4-backend`
* **Weekly worklogs:** `docs/worklogs`

---

# 2. WEEKLY WORKLOG & EVIDENCE LINKS

### Student 1: Cao Đỗ Trí Dũng – 24110083 (Total: 17.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) |
| :--- | :--- | :---: | :--- | :--- |
| 26/12 – 27/12 | Implemented and integrated booking management functionality, including retrieving booking lists and booking details through the backend API. | 4.0 | API Gateway, Lambda, DynamoDB | Booking management handler |
| 28/12 | Integrated and tested booking management operations with the frontend and verified booking status information. | 3.0 | API Gateway, Lambda, DynamoDB, S3 | Week 4 evidence |
| 29/12 | Implemented and tested QR code generation and verification, including valid and invalid QR code cases. | 3.0 | Lambda, Amazon S3 | Week 4 evidence |
| 30/12 | Tested booking validation, duplicate booking prevention, and Student / Lecturer / Admin role demonstrations. | 2.0 | Lambda, DynamoDB, API Gateway | Week 4 evidence |
| 31/12 | Reviewed system integration, organized project documentation and testing evidence, and integrated Week 4 changes into `main`. | 2.0 | GitHub, AWS services | Commits (`main`) |
| 01/01 | Reviewed AWS costs and cleaned up identified project resources after recording the final demonstration. | 3.0 | Cost Explorer, Step Functions, API Gateway, Lambda, DynamoDB, SNS, S3, CloudWatch | Week 4 cleanup evidence |

### Student 2: Nguyễn Công Đại Lộc – 24110106 (Total: 8.0 hours)

| Date | Task Performed | Hrs | AWS Services | Evidence (GitHub Links) |
| :--- | :--- | :---: | :--- | :--- |
| 27/12 – 28/12 | Worked on Week 4 backend implementation and booking management-related functionality. | 2.0 | Lambda, API Gateway, DynamoDB | Week 4 backend branch |
| 29/12 | Implemented and checked backend validation and booking-related test cases. | 2.0 | Lambda, DynamoDB | Week 4 backend branch |
| 30/12 | Ran the Week 4 automated backend test suite and reviewed test results (89/89 tests passed). | 2.0 | pytest, Python, GitHub | Week 4 backend branch |
| 31/12 | Reviewed test results, organized backend changes, and prepared implementation evidence for the final project handover. | 2.0 | GitHub, pytest | Repository |

---

# 3. FINAL PROJECT HANDOVER AND ACCEPTANCE DOSSIER

* **GitHub Source Code Repository:** Complete source code, commits from Week 1 to Week 4, project documentation, deployment instructions, and implementation evidence.
* **Complete System Demo Video:** File `DEMO.mp4` (≤ 10 minutes)
* **Final Project Report:** Word report documenting system architecture, AWS service implementation, functional testing results, actual AWS cost review (approximately $0.00 for the selected period), and AWS resource cleanup on 01/01/2027.
* **Weekly Worklogs:** Complete worklogs for all four weeks for both team members, stored in `docs/worklogs/` – GitHub Worklogs.
```[cite: 16]
