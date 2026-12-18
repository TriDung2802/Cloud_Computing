# API Gateway Configuration – Week 2

## 1. API Information

| Property | Value |
|---|---|
| API Name | EquipmentBookingAPI |
| API ID | cqf03ogl67 |
| Region | us-east-1 |
| Stage | dev |
| API Type | REST API |
| Integration | AWS Lambda Proxy Integration |

## 2. API Endpoint

Base URL:

`https://cqf03ogl67.execute-api.us-east-1.amazonaws.com/dev`

## 3. API Routes

| Method | Resource Path | Lambda Function | Description |
|---|---|---|---|
| GET | /resources | resources_handler | Retrieve all resources |
| GET | /resources/{id} | resources_handler | Retrieve resource details |
| POST | /bookings | booking_handler | Create a booking |

## 4. CORS Configuration

OPTIONS methods are configured to support cross-origin requests.

## 5. Deployment

- Deployment stage: `dev`
- Integration type: Lambda Proxy Integration
- AWS Region: `us-east-1`

## 6. Testing Results

| Test Case | Expected Result | Actual Result |
|---|---|---|
| GET /resources | 200 OK | Passed |
| GET /resources/{id} | 200 OK | Passed |
| POST /bookings | 201 Created | Passed |
| Duplicate booking | 409 Conflict | Passed |

## 7. Notes

API Gateway execution logging could not be enabled because the AWS Academy Learner Lab account does not have a CloudWatch Logs role ARN configured at the account level.
