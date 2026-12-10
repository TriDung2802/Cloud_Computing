# System Architecture – Equipment and Laboratory Booking System

## 1. Overview

The Equipment and Laboratory Booking System is a web-based application that allows students and lecturers to view available equipment and laboratories and submit booking requests.

The system uses AWS serverless services to handle application requests, process booking operations, store data, manage approval workflows, and send notifications.

The architecture consists of the following main components:

- Frontend: HTML, CSS, and JavaScript.
- Amazon API Gateway.
- AWS Lambda.
- Amazon DynamoDB.
- AWS Step Functions.
- Amazon SNS.
- Amazon S3.
- Amazon CloudWatch.

**Implementation status:** Some components have already been deployed and tested on AWS. Other components belong to the planned target architecture and will be implemented in subsequent project phases.

## 2. Architecture Diagram

```mermaid
flowchart TB
    U["Users<br/>Student / Lecturer / Admin"]
    FE["Frontend<br/>HTML / CSS / JavaScript"]
    API["Amazon API Gateway"]

    subgraph L["AWS Lambda"]
        RH["resources_handler"]
        BH["booking_handler"]
        AH["approval_handler"]
        QH["qr_handler"]
        RE["returns_handler"]
        RP["reports_handler"]
    end

    subgraph D["Amazon DynamoDB"]
        US[("Users")]
        RS[("Resources")]
        BK[("Bookings")]
        BS[("BookingSlots")]
    end

    SF["AWS Step Functions"]
    SNS["Amazon SNS"]
    S3["Amazon S3"]
    CW["Amazon CloudWatch"]

    U -.-> FE
    FE -.-> API
    API -.-> RH
    API -.-> BH
    API -.-> AH
    API -.-> QH
    API -.-> RE
    API -.-> RP

    RH --> RS
    BH --> RS
    BH --> BK
    BH --> BS

    BH -.->|start approval| SF
    AH -.->|approve / reject| SF
    SF -.-> BK
    SF -.-> BS
    SF -.-> SNS
    RE -.-> BK
    QH -.-> RS
    QH -.-> S3
    RP -.-> BK
    RP -.-> S3
    RH --> CW
    BH --> CW

    classDef planned stroke-dasharray: 5 5
    class FE,API,AH,QH,RE,RP,SF,SNS planned
```

Dashed borders and dashed arrows mark planned components and connections. Solid ones reflect what is in the current code or reported as deployed. The `Users` table exists but no current function reads it.

## 3. Components and Responsibilities

### 3.1 Frontend

**Technology:** HTML, CSS, JavaScript.

The frontend provides the user interface for students, lecturers, and administrators.

Main responsibilities:
- Display available equipment and laboratories.
- Allow users to submit booking requests.
- Display booking information and status.
- Provide administrative interfaces.

The frontend is planned to be hosted on Amazon S3.

### 3.2 Amazon API Gateway

API Gateway acts as the entry point for frontend requests.

Main responsibilities:
- Receive HTTP requests.
- Provide REST API endpoints.
- Route requests to the appropriate Lambda functions.
- Return responses to the frontend.

### 3.3 AWS Lambda

AWS Lambda executes backend application logic using Python.

Planned functions:

| Lambda Function | Responsibility |
|---|---|
| resources_handler | Retrieve equipment and laboratory information |
| booking_handler | Validate and create booking requests |
| approval_handler | Process booking approval |
| qr_handler | Handle QR code operations |
| returns_handler | Handle equipment return operations |
| reports_handler | Generate system reports |

Currently, `resources_handler` and `booking_handler` have been deployed and tested.

### 3.4 Amazon DynamoDB

DynamoDB stores the system's application data.

The database contains four tables:

- Users: User information and roles.
- Resources: Equipment and laboratory information.
- Bookings: Booking records.
- BookingSlots: Reserved time slots.

### 3.5 AWS Step Functions

Step Functions manages the booking approval workflow.

Planned responsibilities:
- Start the approval process.
- Coordinate workflow steps.
- Handle approval and rejection.
- Connect workflow operations with other AWS services.

### 3.6 Amazon SNS

Amazon SNS provides notification functionality.

Planned responsibilities:
- Send booking notifications.
- Notify users about approval or rejection results.
- Deliver notifications through configured subscriptions, such as email.

### 3.7 Amazon S3

Amazon S3 provides object storage.

The current private S3 bucket is intended to store:
- QR code images.
- Reports.
- Exported files.

Frontend hosting is also planned as a separate deployment task.

### 3.8 Amazon CloudWatch

CloudWatch supports monitoring and logging.

It is intended to:
- Collect Lambda execution logs.
- Help identify application errors.
- Monitor system operations.

## 4. Main System Workflows

### 4.1 View Equipment and Laboratories

1. The user opens the frontend.
2. The frontend sends a GET request to API Gateway.
3. API Gateway invokes `resources_handler`.
4. Lambda retrieves resource information from the Resources table.
5. The response is returned to the frontend.

### 4.2 Submit a Booking Request

1. The user selects equipment or a laboratory.
2. The user selects a booking period.
3. The frontend sends a POST request.
4. API Gateway invokes `booking_handler`.
5. Lambda validates the booking information.
6. Lambda checks resource availability.
7. Lambda creates the booking record and reserves the required time slots using a DynamoDB transaction.
8. The system returns the booking result.

Currently, this workflow has been tested directly through Lambda test events. API Gateway integration has not yet been deployed.

### 4.3 Booking Approval

Planned workflow:

1. A booking request is submitted.
2. Step Functions starts the approval workflow.
3. The responsible person reviews the request.
4. The booking status is updated.
5. SNS sends a notification about the result.

### 4.4 Known Gaps and Open Points

- A rejected or cancelled booking must also delete its `BookingSlots` items, otherwise the time stays blocked.
- There is no authentication yet. `studentId` is taken from the request body and is not checked against `Users`.
- The frontend must URL-encode resource IDs such as `LAB#LAB001` (`LAB%23LAB001`), because `#` marks a URL fragment.
- CORS preflight (`OPTIONS`) must be configured when API Gateway is deployed.
- If the frontend is hosted on S3, a public HTTPS delivery option such as CloudFront should be decided. It should not reuse public access to the private bucket for QR codes and reports.

## 5. Deployment Status

| Component | Current Status |
|---|---|
| Amazon S3 private bucket | Deployed |
| DynamoDB – Users | Created |
| DynamoDB – Resources | Created |
| DynamoDB – Bookings | Created |
| DynamoDB – BookingSlots | Created |
| Lambda – resources_handler | Deployed and tested |
| Lambda – booking_handler | Deployed and tested |
| Amazon API Gateway | Not yet deployed |
| AWS Step Functions | Not yet deployed |
| Amazon SNS | Not yet deployed |
| Frontend | Not yet deployed |
| Additional Lambda functions | Not yet deployed |

## 6. Architecture Summary

The system follows a serverless architecture using AWS managed services.

Amazon API Gateway receives frontend requests, AWS Lambda processes application logic, and Amazon DynamoDB stores application data.

AWS Step Functions and Amazon SNS are planned to support booking approval and notifications. Amazon S3 provides object storage, while Amazon CloudWatch supports monitoring and logging.

This architecture is designed to provide a scalable and maintainable foundation for the Equipment and Laboratory Booking System.
