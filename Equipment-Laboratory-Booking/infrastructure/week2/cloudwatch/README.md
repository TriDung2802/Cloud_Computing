# CloudWatch Monitoring – Week 2

## 1. Overview

Amazon CloudWatch is used to monitor AWS Lambda execution logs and Amazon SNS metrics for the Equipment and Laboratory Booking System.

## 2. Lambda Log Groups

The following Lambda log groups were inspected:

| Lambda Function | CloudWatch Log Group |
|---|---|
| resources_handler | /aws/lambda/resources_handler |
| booking_handler | /aws/lambda/booking_handler |
| approval_handler | /aws/lambda/approval_handler |

## 3. Log Monitoring

The Lambda logs were checked to verify:

- Function execution events.
- START, END and REPORT records.
- Execution duration.
- Memory usage.
- Runtime errors.

The resources_handler logs also showed API Gateway GET request events.

## 4. SNS Monitoring

CloudWatch metrics were inspected for the `BookingNotifications` SNS topic.

The monitored metrics included:

- PublishSize
- NumberOfMessagesPublished
- NumberOfNotificationsDelivered
- NumberOfNotificationsFailed

The metric statistic was configured as Sum with a 5-minute period during inspection.

## 5. API Gateway Monitoring Limitation

API Gateway execution logging was not enabled because the AWS Academy Learner Lab account did not have a CloudWatch Logs role ARN configured in API Gateway account settings.

The API Gateway stage remained operational, and API requests were tested successfully.

## 6. Monitoring Results

- Lambda execution logs were available in CloudWatch.
- SNS metrics were available for the BookingNotifications topic.
- No Lambda execution errors were observed in the inspected approval_handler log stream.
- API Gateway GET and POST operations were tested successfully.

## 7. Notes

CloudWatch monitoring was performed through the AWS Management Console. No CloudWatch alarms or SNS delivery-status logging configuration is claimed in this implementation.
