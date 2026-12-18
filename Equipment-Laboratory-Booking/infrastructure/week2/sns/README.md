# SNS Configuration – Week 2

## 1. SNS Topic Information

| Property | Value |
|---|---|
| Topic Name | BookingNotifications |
| Topic Type | Standard |
| Region | us-east-1 |
| Protocol | Email |
| Subscription Status | Confirmed |

## 2. Topic ARN

`arn:aws:sns:us-east-1:246633795401:BookingNotifications`

## 3. Email Subscription

The SNS topic has an email subscription for the project notification mailbox.

- Protocol: Email
- Subscription status: Confirmed

## 4. Notification Integration

Amazon SNS is integrated with the Equipment Booking Approval workflow in AWS Step Functions.

The workflow publishes notifications for two outcomes:

| Booking Decision | Email Subject |
|---|---|
| APPROVE | Booking Approved |
| REJECT | Booking Rejected |

## 5. Testing Results

- SNS test message published successfully.
- Email subscription confirmed.
- Test notification received successfully.
- Approval workflow successfully sent notification emails for both APPROVE and REJECT outcomes.

## 6. CloudWatch Metrics

The following SNS metrics were checked for the `BookingNotifications` topic:

- PublishSize
- NumberOfMessagesPublished
- NumberOfNotificationsDelivered
- NumberOfNotificationsFailed

## 7. Notes

The current email subscription is configured for the project's test/admin mailbox. Notifications are not dynamically sent to each student's registered email address.
