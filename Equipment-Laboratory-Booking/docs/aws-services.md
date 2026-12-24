# Các dịch vụ AWS trong dự án Equipment and Laboratory Booking System

> Trạng thái theo `architecture.md`: đã triển khai S3 (bucket private), 4 bảng DynamoDB và 2 Lambda. API Gateway, Step Functions, SNS và frontend chưa triển khai.

## Tổng quan

| Dịch vụ | Nhóm | Vai trò dự kiến |
|---|---|---|
| Amazon S3 | Lưu trữ đối tượng | Lưu ảnh QR, báo cáo, file xuất |
| Amazon DynamoDB | CSDL NoSQL | Lưu Users, Resources, Bookings, BookingSlots |
| AWS Lambda | Tính toán serverless | Xử lý nghiệp vụ |
| Amazon API Gateway | Quản lý API | Cổng vào của backend |
| AWS Step Functions | Điều phối quy trình | Phê duyệt đặt lịch |
| Amazon SNS | Nhắn tin pub/sub | Gửi thông báo |

Luồng dự kiến:

```mermaid
flowchart LR
    U[Người dùng] -.->|HTTPS request| API[API Gateway]
    API -.-> L[AWS Lambda]
    L --> DB[(DynamoDB)]
    L -.->|QR, báo cáo| S3[Amazon S3]
    L -.->|Phê duyệt| SF[Step Functions]
    SF -.-> L
    SF -.-> SNS[Amazon SNS]
    SNS -.-> N[Người dùng / Người duyệt]
```

## 1. Amazon S3

**Cách hoạt động.** S3 lưu dữ liệu dưới dạng *object* nằm trong *bucket*. Mỗi object gồm dữ liệu, metadata và một *key* duy nhất trong bucket. Ứng dụng đọc, ghi object qua API/HTTPS. Quyền truy cập được kiểm soát bằng IAM policy, bucket policy và Block Public Access.

**Ưu điểm**
- Độ bền dữ liệu được thiết kế ở mức 99,999999999% (11 số 9).
- Dung lượng tự mở rộng, trả phí theo mức sử dụng.
- Hỗ trợ versioning, mã hóa và lifecycle rule.

**Vai trò trong dự án.** Bucket private hiện tại dùng để lưu ảnh QR, báo cáo và file xuất. Việc host frontend trên S3 là hạng mục dự kiến, triển khai riêng.

**Kết nối**
- CloudFront: phân phối nội dung qua HTTPS, trong khi bucket vẫn để riêng tư. Website endpoint của S3 chỉ hỗ trợ HTTP.
- Lambda: đọc/ghi object qua AWS SDK; S3 Event Notification có thể kích hoạt Lambda.
- SNS: S3 có thể gửi sự kiện đến SNS topic.

## 2. Amazon DynamoDB

**Cách hoạt động.** DynamoDB là CSDL NoSQL dạng key-value và document, được AWS quản lý hoàn toàn. Dữ liệu tổ chức thành *table*, *item* và *attribute*. Khóa chính gồm *Partition Key*, có thể kèm *Sort Key*. Partition Key quyết định cách phân bố dữ liệu. *Global Secondary Index (GSI)* cho phép truy vấn theo khóa khác.

**Ưu điểm**
- Độ trễ thấp ở quy mô lớn, không phải quản lý máy chủ.
- Có chế độ on-demand và provisioned.
- Hỗ trợ *conditional write* và *transaction* (tối đa 100 thao tác trong một transaction ghi).
- Giới hạn cần lưu ý: mỗi item tối đa 400 KB.

**Vai trò trong dự án.** Lưu người dùng, thiết bị/phòng Lab, đơn đặt và các khung giờ đã giữ. Để chống đặt trùng, một transaction có thể vừa tạo booking vừa tạo item khung giờ với điều kiện item đó chưa tồn tại. Nếu một điều kiện sai, toàn bộ transaction bị hủy.

**Kết nối**
- Lambda truy cập bằng AWS SDK, được cấp quyền qua IAM execution role.
- DynamoDB Streams có thể kích hoạt Lambda khi dữ liệu thay đổi.
- Step Functions có thể đọc, ghi item trực tiếp.

## 3. AWS Lambda

**Cách hoạt động.** Lambda chạy mã khi có *event*. AWS tạo môi trường thực thi, gọi hàm *handler*, và tự tăng số môi trường khi có nhiều request đồng thời. Môi trường có thể được tái sử dụng; lần khởi tạo mới gây độ trễ gọi là *cold start*. Mỗi lần chạy tối đa 15 phút.

**Ưu điểm**
- Không phải quản lý máy chủ, tự mở rộng trong giới hạn concurrency.
- Trả phí theo số request và thời gian chạy.
- Hỗ trợ nhiều ngôn ngữ như Python, Node.js, Java.

**Vai trò trong dự án.** `resources_handler` trả danh sách và chi tiết thiết bị/phòng Lab; `booking_handler` tạo đơn đặt lịch. Các hàm approval, qr, returns, reports là dự kiến.

**Kết nối**
- Nhận request từ API Gateway và trả về response.
- Đọc, ghi DynamoDB.
- Khởi chạy Step Functions, publish message đến SNS.
- Ghi log vào Amazon CloudWatch.

## 4. Amazon API Gateway

**Cách hoạt động.** API Gateway nhận request từ client, đối chiếu *route/method* (ví dụ `GET /resources`, `POST /bookings`), chuyển đến backend rồi trả response. Dịch vụ hỗ trợ REST API, HTTP API và WebSocket API; API được triển khai theo *stage*.

**Ưu điểm**
- Quản lý tập trung endpoint, CORS và throttling.
- Hỗ trợ xác thực bằng IAM, Lambda authorizer, JWT hoặc Amazon Cognito (cách cấu hình tùy loại API).
- Tự mở rộng, không cần máy chủ web.
- Thời gian chờ tích hợp có giới hạn (mặc định khoảng 29–30 giây), nên tác vụ dài cần xử lý bất đồng bộ.

**Vai trò trong dự án.** Là cổng vào duy nhất để giao diện web gọi backend.

**Kết nối**
- Gọi Lambda, thường qua *Lambda proxy integration*.
- Có thể tích hợp trực tiếp với Step Functions và một số dịch vụ AWS khác.
- Gửi log, metric đến CloudWatch.

## 5. AWS Step Functions

**Cách hoạt động.** Quy trình được mô tả thành *state machine* bằng Amazon States Language (JSON). Mỗi *state* là một bước: `Task`, `Choice`, `Wait`, `Parallel`, `Succeed`, `Fail`. Dữ liệu được truyền giữa các bước. Standard Workflow chạy tối đa 1 năm; Express Workflow tối đa 5 phút.

**Ưu điểm**
- Trực quan, dễ theo dõi từng lần thực thi.
- Có sẵn cơ chế `Retry` và `Catch`.
- Có thể tạm dừng chờ phản hồi bằng *task token* (`.waitForTaskToken`).

**Vai trò trong dự án.** Điều phối phê duyệt dự kiến: nhận đơn, thông báo người duyệt, chờ quyết định, cập nhật trạng thái và báo kết quả. Nên dùng Standard Workflow vì việc chờ duyệt có thể kéo dài.

**Kết nối**
- Được Lambda hoặc API Gateway khởi chạy.
- Gọi Lambda để xử lý nghiệp vụ.
- Cập nhật DynamoDB, publish đến SNS trực tiếp.
- API phê duyệt gọi `SendTaskSuccess` hoặc `SendTaskFailure` để quy trình chạy tiếp.

## 6. Amazon SNS

**Cách hoạt động.** SNS theo mô hình *publish/subscribe*. Bên gửi publish message vào *topic*, SNS chuyển đến các *subscriber* đã đăng ký, như email, SMS, Lambda, SQS hoặc HTTP/HTTPS.

**Ưu điểm**
- Tách rời bên gửi và bên nhận.
- Một message đến được nhiều đích (*fan-out*).
- Được quản lý hoàn toàn, hỗ trợ lọc message theo subscription.

**Vai trò trong dự án.** Báo cho người duyệt khi có đơn mới và báo kết quả đặt lịch.

**Lưu ý.** Email subscriber phải xác nhận đăng ký. Một topic gửi cho mọi subscriber (trừ khi dùng filter policy), nên gửi riêng cho từng người dùng cần thiết kế thêm hoặc dùng Amazon SES.

**Kết nối**
- Nhận message từ Lambda, Step Functions, S3 hoặc CloudWatch Alarm.
- Chuyển message đến Lambda, SQS hoặc người nhận.

## Tài liệu tham khảo

- https://docs.aws.amazon.com/s3/
- https://docs.aws.amazon.com/dynamodb/
- https://docs.aws.amazon.com/lambda/
- https://docs.aws.amazon.com/apigateway/
- https://docs.aws.amazon.com/step-functions/
- https://docs.aws.amazon.com/sns/
