# Approval Workflow – approval_handler và AWS Step Functions

> Phạm vi Week 2: Lambda `approval_handler` (duyệt / từ chối booking) và state machine `approval-workflow` gọi Lambda này. Thông báo SNS và bước chờ người duyệt (`.waitForTaskToken`) chưa làm trong tuần này (xem mục 7).

## 1. Các file

| File | Nội dung |
|---|---|
| `backend/approval_handler/lambda_function.py` | Lambda duyệt / từ chối booking |
| `step-functions/approval-workflow.json` | Định nghĩa state machine (Amazon States Language) |
| `tests/test_approval_handler.py` | Test Lambda trên DynamoDB giả lập (moto) |
| `tests/test_state_machine.py` | Test cấu trúc state machine và chạy thử các nhánh |
| `tests/asl_simulator.py`, `tests/conftest.py` | Công cụ hỗ trợ test |
| `requirements-dev.txt` | Thư viện cần để chạy test |

## 2. approval_handler

### 2.1 Input

```json
{
  "bookingId": "3f1c...-uuid",
  "action": "APPROVE",
  "approverId": "L01",
  "reason": "Lab bảo trì"
}
```

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `bookingId` | Có | Chuỗi không rỗng |
| `action` | Có | `APPROVE` hoặc `REJECT` (không phân biệt hoa thường) |
| `approverId` | Không | Ghi vào `decidedBy` |
| `reason` | Không | Tối đa 500 ký tự, ghi vào `decisionReason` |

Lambda nhận được hai kiểu gọi:
- **Trực tiếp / Step Functions:** event chính là object ở trên. Kết quả trả về là dict phẳng `{"statusCode": 200, "status": "APPROVED", ...}` để Choice state đọc `$.statusCode`.
- **API Gateway (Lambda proxy, sau này):** dữ liệu nằm trong `event.body`, `bookingId` có thể lấy từ `pathParameters.id`. Kết quả trả về theo dạng `{statusCode, headers, body}`.

### 2.2 Xử lý

1. Kiểm tra input. Sai thì trả **400**.
2. Đọc booking bằng `get_item` với `ConsistentRead=True`. Không có thì trả **404**.
3. **Kiểm tra trạng thái trước khi xử lý.** Nếu `status` khác `PENDING` thì trả **409** kèm trạng thái hiện tại.
4. **APPROVE:** `update_item` đặt `status = APPROVED`, `decidedAt`, `decidedBy`, `decisionReason`, với điều kiện `#s = :pending`. Các slot vẫn được giữ.
5. **REJECT:** dùng **một** `TransactWriteItems` gồm:
   - Update booking thành `REJECTED`, với điều kiện `status = PENDING`.
   - Delete từng slot 1 giờ của booking (tính lại từ `startTime`/`endTime` giống `booking_handler`), với điều kiện `attribute_not_exists(resourceId) OR bookingId = :bid`. Điều kiện này có nghĩa là chỉ xoá slot thuộc chính booking này; slot đã mất sẵn thì bỏ qua.

   Nếu bất kỳ điều kiện nào sai thì cả transaction bị huỷ: booking giữ nguyên `PENDING` và không slot nào bị xoá. Lambda trả **409**.
6. Thành công thì trả **200** kèm `booking` và `releasedSlots` (danh sách slot đã giải phóng, rỗng khi duyệt).

### 2.3 Mã trạng thái

| Code | Khi nào |
|---|---|
| 200 | Duyệt / từ chối thành công |
| 400 | Thiếu `bookingId`, `action` sai, JSON lỗi, `reason` quá dài |
| 404 | Không có booking |
| 409 | Booking đã `APPROVED`/`REJECTED`; hai người duyệt cùng lúc; slot đang thuộc booking khác |
| 500 | Lỗi không lường trước (ghi log CloudWatch) |

### 2.4 Chống xử lý trùng

Bước 3 đọc trạng thái trước để trả lỗi rõ ràng. Tuy vậy, hai request có thể cùng đọc thấy `PENDING`. Vì thế phép ghi ở bước 4 và 5 có thêm điều kiện `status = PENDING` do DynamoDB kiểm tra ngay lúc ghi: chỉ request đến trước thành công, request sau nhận 409.

### 2.5 Thuộc tính mới trong bảng Bookings

| Thuộc tính | Kiểu | Mô tả |
|---|---|---|
| `decidedAt` | String (UTC `YYYY-MM-DDTHH:MM:SSZ`) | Thời điểm duyệt / từ chối |
| `decidedBy` | String | `approverId` nếu có |
| `decisionReason` | String | Lý do nếu có |

## 3. State machine `approval-workflow`

```mermaid
flowchart TD
    S([Start]) --> V{ValidateInput}
    V -->|action = APPROVE| A[ApproveBooking<br/>Lambda approval_handler]
    V -->|action = REJECT| R[RejectBooking<br/>Lambda approval_handler]
    V -->|input sai| F1([InvalidInput - Fail])
    A --> CA{CheckApproveResult}
    R --> CR{CheckRejectResult}
    CA -->|200| OK1([BookingApproved - Succeed])
    CR -->|200| OK2([BookingRejected - Succeed])
    CA & CR -->|400| F1
    CA & CR -->|404| F2([BookingNotFound - Fail])
    CA & CR -->|409| F3([AlreadyProcessed - Fail])
    CA & CR -->|khác| F4([HandlerError - Fail])
    A & R -.->|Lambda lỗi / timeout| F4
```

- **Input:** giống input của Lambda, ví dụ `{"bookingId": "...", "action": "REJECT", "reason": "..."}`.
- **ValidateInput (Choice):** kiểm tra có `bookingId` dạng chuỗi và `action` là `APPROVE` hoặc `REJECT`. Input sai thì dừng ngay, không gọi Lambda.
- **ApproveBooking / RejectBooking (Task):** gọi `arn:aws:states:::lambda:invoke` với `FunctionName = approval_handler`. Kết quả được lưu vào `$.approval` (`statusCode` và `response`), input gốc vẫn được giữ lại.
  - `Retry`: thử lại 3 lần (2s, 4s, 8s) khi gặp lỗi dịch vụ Lambda hoặc bị throttling.
  - `Catch States.ALL` chuyển sang `HandlerError`.
- **CheckApproveResult / CheckRejectResult (Choice):** chuyển `statusCode` thành trạng thái kết thúc. Mỗi kết quả có một state riêng, nên trên tab *Graph view* của console nhìn là biết ngay execution kết thúc theo nhánh nào.
- Loại workflow: **Standard**. Bước chờ người duyệt thêm vào sau có thể kéo dài nhiều giờ, mà Express chỉ chạy tối đa 5 phút.

## 4. Triển khai trên AWS Console

### 4.1 Lambda `approval_handler`
1. Vào Lambda → **Create function**: tên `approval_handler`, runtime **Python 3.12** (hoặc bản Python 3.x mà nhóm dùng cho các Lambda khác).
2. Dán nội dung `backend/approval_handler/lambda_function.py` vào `lambda_function.py` rồi bấm **Deploy**.
3. Vào **Configuration → Environment variables**: `BOOKINGS_TABLE = Bookings`, `BOOKING_SLOTS_TABLE = BookingSlots`.
4. Vào **Configuration → General configuration**: Timeout 10 giây.
5. Quyền của execution role. Nếu dùng AWS Academy Learner Lab thì không tạo được role mới, chọn **LabRole**. Nếu dùng tài khoản thường thì gắn `AWSLambdaBasicExecutionRole` cùng policy sau:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:<region>:<account-id>:table/Bookings"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:DeleteItem"],
      "Resource": "arn:aws:dynamodb:<region>:<account-id>:table/BookingSlots"
    }
  ]
}
```

`TransactWriteItems` không có quyền riêng. Nó dùng quyền của từng thao tác bên trong (`UpdateItem`, `DeleteItem`).

### 4.2 State machine
1. Vào Step Functions → **Create state machine**. Chọn **Blank**, sau đó chuyển sang tab **Code** và dán nội dung `step-functions/approval-workflow.json`.
2. Loại: **Standard**. Tên: `approval-workflow`.
3. Execution role: chọn **LabRole** nếu dùng Learner Lab. Nếu không, để console tự tạo role, rồi kiểm tra role đó có `lambda:InvokeFunction` trên `approval_handler`.
4. Nếu Lambda nằm ở tài khoản hoặc region khác, đổi `FunctionName` thành ARN đầy đủ.

### 4.3 Chạy thử trên console
1. Tạo một booking bằng `booking_handler` (Test event như tuần 1) và copy `bookingId` trong kết quả.
2. Vào Step Functions → `approval-workflow` → **Start execution** với input:
   ```json
   { "bookingId": "<bookingId>", "action": "REJECT", "approverId": "L01", "reason": "Test" }
   ```
3. Trong **Graph view**, kết quả đúng là kết thúc ở `BookingRejected`. Sau đó vào DynamoDB kiểm tra: booking có `status = REJECTED`, các item tương ứng trong `BookingSlots` đã bị xoá.
4. Chạy lại đúng input đó lần nữa: execution phải kết thúc ở `AlreadyProcessed` (Failed).

## 5. Kiểm thử trên máy (moto)

Cài đặt (Python 3.12+, trong virtual env):

```bash
pip install -r requirements-dev.txt
python -m pytest tests -v
```

Các test chạy trên DynamoDB giả lập bằng moto, không gọi tới tài khoản AWS. `test_state_machine.py` dùng `tests/asl_simulator.py`, một bộ chạy ASL tối giản chỉ hỗ trợ đúng các state đang dùng, để kiểm tra logic rẽ nhánh. Bộ này không thay thế được việc chạy trên Step Functions thật (mục 4.3) hoặc trên AWS Step Functions Local.

| Nhóm | Trường hợp | Kết quả mong đợi |
|---|---|---|
| Booking hợp lệ | Duyệt booking PENDING | 200, `APPROVED`, slot được giữ |
| Booking hợp lệ | `action` viết thường (`approve`) | 200 |
| Booking bị từ chối | Từ chối booking PENDING | 200, `REJECTED`, chỉ slot của booking đó bị xoá; booking liền kề không bị ảnh hưởng |
| Booking bị từ chối | Một slot đã mất sẵn | 200 |
| Booking bị từ chối | Một slot đang thuộc booking khác | 409, không thay đổi gì |
| Booking bị từ chối | Tạo → từ chối → đặt lại cùng khung giờ (cần `backend/booking_handler/lambda_function.py`) | 201 → 200 → 201 |
| Đã xử lý trước đó | Duyệt lại booking đã APPROVED | 409 |
| Đã xử lý trước đó | Từ chối booking đã APPROVED | 409, slot được giữ |
| Đã xử lý trước đó | Từ chối rồi duyệt | 409, vẫn `REJECTED` |
| Input | `bookingId` không tồn tại | 404 |
| Input | Thiếu hoặc sai `bookingId` / `action` / `approverId` / `reason` | 400 |
| API Gateway | Body JSON và `pathParameters.id` | 200, đúng dạng proxy |
| API Gateway | Body không phải JSON | 400 |
| Step Functions | Nhánh APPROVE | `BookingApproved` |
| Step Functions | Nhánh REJECT | `BookingRejected`, slot đã được xoá |
| Step Functions | Booking đã xử lý | `AlreadyProcessed` |
| Step Functions | Booking không tồn tại | `BookingNotFound` |
| Step Functions | Input sai | `InvalidInput`, không gọi Lambda |
| Step Functions | Lambda lỗi hoặc trả 500 | `HandlerError` |

## 6. Hạn chế đã biết

- Chưa có xác thực, nên `approverId` lấy từ input và chưa kiểm tra người này có quyền duyệt (role `LECTURER`/`ADMIN` trong bảng `Users`) hay không.
- Mới có duyệt và từ chối. Huỷ booking (cancel) do người đặt thực hiện chưa có. Khi làm, có thể dùng lại `reject_booking` với trạng thái `CANCELLED`.
- Slot được tính lại từ `startTime`/`endTime`. Nếu sau này đổi cách chia slot ở `booking_handler` thì phải sửa ở cả hai nơi.
- `booking_handler` chưa tự khởi chạy state machine. Hiện tại execution được bắt đầu thủ công trên console.

## 7. Hướng mở rộng (tuần sau)

1. `booking_handler` gọi `StartExecution` sau khi tạo booking thành công.
2. Thêm state `.waitForTaskToken`: gửi task token cho người duyệt qua SNS, rồi `approval_handler` (gọi qua API Gateway) dùng `SendTaskSuccess` với kết quả APPROVE/REJECT để workflow chạy tiếp.
3. Thêm state `arn:aws:states:::sns:publish` sau `BookingApproved` và `BookingRejected` để báo kết quả cho người đặt.

## 8. Git

```bash
git checkout -b feature/week2-approval-workflow
git add backend/approval_handler step-functions docs/approval-workflow.md tests requirements-dev.txt
git commit -m "Add approval_handler Lambda, approval Step Functions workflow and tests"
git push -u origin feature/week2-approval-workflow
```
