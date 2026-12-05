# Buổi 11–12: Thiết kế Webhook cho Hệ thống Thanh toán (Hands-on & Demonstration)

Thư mục `ex_Week11/` triển khai trọn bộ bài tập **Hands-on trang 33** (*Thiết kế webhook cho hệ thống thanh toán*) và phần **Demonstration trang 34** (*Retry với Exponential Backoff + Idempotency*)

---

## Phần 1: Trả lời bài Hands-on (Trang 33)

### Câu a: Payload JSON cho sự kiện `payment.paid`

```json
{
  "event_id": "evt_7f9c2a1b-4d3e-4a8b-9c1d-2e3f4a5b6c7d",
  "event_type": "payment.paid",
  "created_at": "2026-12-02T07:30:00Z",
  "api_version": "2026-12-01",
  "data": {
    "payment_id": "pay_987654321",
    "order_id": "ORD-2026-0042",
    "amount": 500000,
    "currency": "VND",
    "status": "paid",
    "paid_at": "2026-12-02T07:29:58Z"
  }
}
```

#### Vai trò từng trường

| Trường | Kiểu dữ liệu | Vai trò |
|---|---|---|
| `event_id` | String (UUID) | Định danh duy nhất cho **sự kiện**, được giữ nguyên qua mọi lần retry để Receiver làm **Idempotency / Deduplication** |
| `event_type` | String | Loại sự kiện (`"payment.paid"`), giúp Merchant định tuyến đúng handler xử lý |
| `created_at` | String (ISO-8601 UTC) | Thời điểm sự kiện được tạo ra ở phía Cổng thanh toán |
| `api_version` | String | Phiên bản schema của payload webhook để đảm bảo tương thích ngược khi nâng cấp API |
| `data.payment_id` | String | Mã giao dịch thanh toán tại Cổng thanh toán (dùng để đối soát) |
| `data.order_id` | String | Mã đơn hàng phía Merchant cần cập nhật trạng thái sang đã thanh toán |
| `data.amount` | Number | Số tiền đã thanh toán (nên dùng đơn vị nhỏ nhất như đồng hoặc xu để tránh sai số dấu phẩy động). |
| `data.currency` | String (ISO 4217) | Loại tiền tệ (`"VND"`, `"USD"`, ...) |
| `data.status` | String | Trạng thái thanh toán hiện tại (`"paid"`) |
| `data.paid_at` | String (ISO-8601 UTC) | Thời điểm giao dịch thanh toán thành công thực tế |

---

### Câu b: Xử lý khi Merchant sập lần đầu & nhận trùng sự kiện

1. **Phía Sender (Cổng thanh toán):**
   - Áp dụng cơ chế giao hàng **At-least-once delivery**: nếu Merchant trả về lỗi `5xx` (`500`, `502`, `503`, `504`) hoặc bị `timeout` / lỗi kết nối, Sender tự động đưa job vào hàng đợi thử lại
   - Sử dụng **Exponential Backoff + Jitter** (ví dụ chờ `1s -> 2s -> 4s -> 8s...` cộng thêm khoảng trễ ngẫu nhiên nhỏ `0–300ms`) để tránh hiệu ứng *thundering herd* làm sập Merchant khi vừa khởi động lại.
   - **Bắt buộc giữ nguyên `event_id`** trong payload và header qua tất cả các lần retry.
   - Giới hạn số lần thử tối đa (ví dụ `max_retries = 5`); nếu vẫn thất bại, đẩy sự kiện vào **Dead Letter Queue (DLQ)** để cảnh báo và xử lý thủ công/sau đó.

2. **Phía Receiver (Merchant):**
   - Áp dụng mô hình **Idempotent Consumer**:
     - Lưu `event_id` vào bảng `processed_webhook_events` (DB có `UNIQUE` constraint trên `event_id`) hoặc Redis **trong cùng một transaction** với nghiệp vụ cập nhật đơn hàng / cộng doanh thu.
     - Nếu `event_id` đã tồn tại (nhận trùng sự kiện do retry hoặc mạng chập chờn): **bỏ qua hoàn toàn xử lý nghiệp vụ** (không cộng tiền lần 2, không gửi lại email xác nhận) và **trả về ngay HTTP `200 OK`** để Sender biết đã nhận thành công và ngừng retry.

---

### Câu c: Header xác thực & cơ chế chống trùng / chống Replay Attack

#### Các HTTP Header đề xuất

| Header | Định dạng / Giá trị mẫu | Mục đích |
|---|---|---|
| `X-Webhook-Id` | `evt_7f9c2a1b-4d3e-4a8b-9c1d-2e3f4a5b6c7d` | Truyền nhanh `event_id` ở tầng HTTP header để log/trace và kiểm tra trùng. |
| `X-Webhook-Timestamp` | `1796196600` (Unix epoch seconds) | Ghi nhận thời điểm ký gửi request; dùng để từ chối các request quá cũ (**chống Replay Attack**). |
| `X-Webhook-Signature` | `sha256=5d41402abc4b2a76b9719d911017c592...` | Chữ ký HMAC-SHA256 tính theo công thức:<br>`HMAC_SHA256(webhook_secret, timestamp + "." + raw_body)` |

#### Quy trình 4 bước xác thực & Deduplication tại Receiver

1. **Kiểm tra Timestamp (Chống Replay Attack):**
   - Đọc `X-Webhook-Timestamp`. Nếu thiếu, không phải số nguyên, hoặc chênh lệch `|now - timestamp| > 300` giây (5 phút) → trả về **`401 Unauthorized`**
2. **Xác thực chữ ký HMAC-SHA256 (Chống giả mạo):**
   - Lấy **raw request body** (byte gốc chưa parse JSON), ghép chuỗi `f"{timestamp}.".encode() + raw_body`, tính `HMAC_SHA256` bằng `webhook_secret` dùng chung
   - So sánh an toàn theo thời gian hằng (`hmac.compare_digest`) với `X-Webhook-Signature`. Nếu sai → trả về **`401 Unauthorized`**
3. **Kiểm tra Idempotency / Deduplication (Chống xử lý trùng):**
   - Kiểm tra `event_id` đã có trong tập sự kiện đã xử lý chưa
   - Nếu đã tồn tại → ghi log `"Duplicate event ignored"` và trả về ngay **`200 OK`**
4. **Thực thi nghiệp vụ & lưu `event_id` nguyên tử (Atomic):**
   - Cập nhật trạng thái đơn hàng / cộng sổ cái doanh thu và lưu `event_id` vào danh sách đã xử lý, sau đó trả về **`200 OK`**

---

## Phần 2: Hướng dẫn chạy Demonstration (Trang 34)

### 1. Cài đặt thư viện
```bash
pip install -r requirements.txt
```

### 2. Chạy tự động toàn bộ kịch bản bằng script
```bash
bash test_demo.sh
```
Script sẽ tự động:
1. Khởi động `webhook_receiver.py` ở cổng `8011` (bật chế độ giả lập lỗi `500` ở lần gọi đầu tiên của mỗi `event_id`)
2. Chạy `payment_sender.py`:
   - **Lần 1**: Receiver trả về **`500 Internal Server Error`** → Sender tự động retry với Exponential Backoff + Jitter
   - **Lần 2**: Receiver nhận lại **cùng `event_id`**, xử lý thành công và trả về **`200 OK`**
3. Gửi lại đúng `event_id` đó thêm 1 lần nữa → Receiver nhận ra trùng lặp, log `"Duplicate event ignored"` và trả **`200 OK`**
4. Kiểm tra `GET /ledger` → chứng minh doanh thu chỉ được cộng **đúng 1 lần**

### 3. Chạy thủ công trên 2 terminal

**Terminal 1 – Khởi động Merchant Receiver (cổng 8011):**
```bash
python webhook_receiver.py
```

**Terminal 2 – Khởi động Payment Sender:**
```bash
# Chạy demo retry (lần 1 gặp 500 -> retry lần 2 thành công 200)
python payment_sender.py --amount 500000 --order-id ORD-2026-0042

# Gửi trùng cùng event_id để test Idempotency
python payment_sender.py --event-id evt_demo_dup --duplicate-test

# Kiểm tra chữ ký sai -> bị chặn 401
python payment_sender.py --bad-signature

# Xem sổ cái doanh thu
curl -s http://localhost:8011/ledger | python -m json.tool
```
