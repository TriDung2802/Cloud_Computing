# Giải thích hai Lambda: resources_handler và booking_handler

Cả hai viết bằng Python, dùng `boto3`. Tên bảng lấy từ biến môi trường, kết nối được tạo ngoài `lambda_handler` để tái sử dụng giữa các lần chạy. Quyền truy cập DynamoDB do IAM execution role cấp.

| Lambda | Chức năng | Phương thức dự kiến | Biến môi trường |
|---|---|---|---|
| resources_handler | Xem danh sách, chi tiết thiết bị/phòng Lab | GET | `RESOURCES_TABLE` |
| booking_handler | Tạo đơn đặt lịch | POST | `BOOKINGS_TABLE`, `BOOKING_SLOTS_TABLE`, `RESOURCES_TABLE` |

Code không kiểm tra `httpMethod`. Việc phân biệt GET/POST sẽ do route của API Gateway (chưa triển khai) đảm nhiệm.

## 1. resources_handler (GET)

- Có `pathParameters.id`: gọi `get_item`. Tìm thấy trả **200**, không thấy trả **404**.
- Không có `id`: gọi `scan` và lặp theo `LastEvaluatedKey` để lấy hết dữ liệu, trả `{count, resources}`.
- `decimal_to_number` đổi kiểu `Decimal` của DynamoDB sang số để `json.dumps` xử lý được.
- Lỗi khác trả **500**.

Danh sách trả về gồm cả tài nguyên không ở trạng thái `AVAILABLE`.

## 2. booking_handler (POST)

### 2.1 Đọc và kiểm tra dữ liệu đầu vào

Dữ liệu lấy từ `event.body`; nếu không có body thì dùng chính `event` (tiện cho test trên console).

| Kiểm tra | Kết quả khi sai |
|---|---|
| Đủ `studentId`, `resourceId`, `startTime`, `endTime` | 400 |
| Thời gian có múi giờ | 400 |
| `endTime` sau `startTime` | 400 |
| Hai mốc là giờ tròn | 400 |
| `startTime` ở tương lai (so theo UTC) | 400 |

### 2.2 Kiểm tra khả dụng

1. Đọc `Resources` theo `resourceId`: không có trả **404**.
2. `status` khác `AVAILABLE` trả **409**.
3. Trùng giờ được kiểm tra trong transaction ở bước 2.3, không đọc trước.

### 2.3 Tạo booking và giữ chỗ

1. Đổi thời gian sang UTC, chia thành các slot 1 giờ.
2. Tạo `bookingId` bằng UUID, trạng thái `PENDING`.
3. `transact_write_items` ghi một item vào `Bookings` và mỗi slot một item vào `BookingSlots`.
4. Mỗi slot có điều kiện `attribute_not_exists(resourceId)`.
5. Thành công trả **201** kèm `booking` và `reservedSlots`.

### 2.4 Xử lý đặt trùng

Nếu một slot đã tồn tại, cả transaction bị hủy, không có dữ liệu nào được ghi. Code bắt `TransactionCanceledException` và trả **409**. Vì DynamoDB thực hiện kiểm tra và ghi trong cùng một transaction, hai người đặt cùng lúc không thể cùng giữ một slot.

Ví dụ request:

```json
{
  "studentId": "S1",
  "resourceId": "LAB#LAB001",
  "startTime": "2030-01-01T08:00:00+07:00",
  "endTime": "2030-01-01T10:00:00+07:00"
}
```

## 3. Kết quả chạy thử

Chạy trên DynamoDB giả lập (thư viện `moto`), không phải tài khoản AWS của nhóm.

| Trường hợp | Kết quả |
|---|---|
| Đặt 08:00-10:00 | 201 |
| Đặt lại đúng khung đó | 409 |
| Đặt 09:00-11:00 (chồng một phần) | 409 |
| Đặt 10:00-11:00 (liền kề) | 201 |
| `startTime` sai định dạng | 500 |
| Body không phải JSON hợp lệ | 500 |
| Đặt 100 giờ liên tục | 500 |
| `studentId` không tồn tại | 201 |
| Xem danh sách / xem ID không tồn tại | 200 / 404 |

## 4. Đề xuất cải thiện (chưa sửa code)

1. Trả **400** cho JSON hoặc định dạng thời gian không hợp lệ.
2. Giới hạn thời lượng đặt (tối đa 99 giờ do giới hạn transaction).
3. Lấy danh tính từ bước xác thực và đối chiếu với bảng `Users`.
4. Đọc `CancellationReasons` để chỉ báo "đã được đặt" khi điều kiện slot thất bại.
5. Khi từ chối hoặc hủy đơn, xóa các slot tương ứng.
