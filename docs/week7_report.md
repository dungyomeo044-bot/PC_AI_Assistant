# BÁO CÁO KỸ THUẬT TUẦN 7: TỐI ƯU NGHIỆP VỤ CSDL & QUẢN LÝ NGỮ CẢNH LLM

## 1. Mục tiêu Tuần 7
- Nâng cấp cơ chế truyền ngữ cảnh từ tầng truy vấn SQL/Python sang mô hình ngôn ngữ lớn (Gemini API) thông qua gói siêu dữ liệu trạng thái (`context_meta`).
- Đánh giá hồi quy toàn diện trên bộ 32 kịch bản kiểm thử chuẩn hóa (`v2_1`) và đối chiếu trực tiếp với phiên bản Tuần 6 (`v2`).
- Giải quyết triệt để tình trạng mô hình trả lời lan man hoặc tự suy đoán khi dữ liệu đầu vào bị khuyết (`NULL`) hoặc không tìm thấy bản ghi khớp điều kiện.

---

## 2. Phân tích lựa chọn kiến trúc: Truy vấn có cấu trúc + `context_meta` vs. RAG truyền thống
Đối với bài toán tư vấn cấu hình và kiểm tra tương thích phần cứng PC:
- **Hạn chế của RAG thuần túy (Vector Search):** Dữ liệu linh kiện (giá bán, công suất TDP, chiều dài GPU, chuẩn socket, bus RAM) mang tính định lượng cao và đòi hỏi phép so sánh toán học chính xác (`<=`, `>=`, `==`). Tìm kiếm ngữ nghĩa theo vector dễ truy xuất nhầm linh kiện gần tên gọi nhưng sai thông số kỹ thuật.
- **Giải pháp áp dụng (`SQL + Python Rule Engine + context_meta`):**
  1. Truy vấn chính xác các bản ghi từ PostgreSQL theo bộ lọc nghiệp vụ.
  2. Kiểm tra ràng buộc vật lý/điện năng bằng Python trước khi đưa sang LLM.
  3. Đóng gói kết quả kèm `context_meta` (`backend/services/context_builder.py`) để định hướng ranh giới trả lời cho LLM.

---

## 3. Cơ chế đóng gói ngữ cảnh `context_meta`
Thay vì chỉ gửi dữ liệu thô (`sql_result`), hệ thống chuẩn hóa 4 nhóm thông tin gửi kèm trong prompt:
1. **`data_status`:** Phân loại trạng thái dữ liệu thành 3 mức tường minh:
   - `FOUND`: Tìm thấy đầy đủ bản ghi thỏa mãn điều kiện.
   - `PARTIAL_NULL`: Tìm thấy bản ghi nhưng một số cột thông số bị khuyết (`NULL`).
   - `NOT_FOUND`: Không có bản ghi nào trong CSDL đáp ứng yêu cầu.
2. **`filters_applied`:** Ghi nhận chính xác các tham số đã dùng để lọc (ngân sách, mục đích sử dụng, mã linh kiện, triệu chứng lỗi).
3. **`null_fields`:** Liệt kê danh sách các trường dữ liệu đang bị trống (`detect_null_fields`) để LLM chủ động báo *"Chưa đủ dữ liệu để xác định"* tại đúng vị trí thiếu, không tự bịa số liệu bù vào.
4. **`rule_check`:** Kết quả kiểm tra logic từ Python (ví dụ: `budget_sufficient`, `pre_os_hardware_scope`, kết quả đối chiếu tương thích).

---

## 4. Kết quả đánh giá hồi quy (`v2` vs `v2_1`)

Thực nghiệm chạy tự động qua `tests/run_eval.py` trên 32 test cases (`--sleep 4.5`):

| Chỉ số đánh giá | Phiên bản `v2` (Tuần 6) | Phiên bản `v2_1` (Tuần 7) | Mức thay đổi & Nhận xét |
| :--- | :---: | :---: | :--- |
| **Tỷ lệ hoàn tất (`ok`)** | `32 / 32` (`100%`) | `32 / 32` (`100%`) | Duy trì độ ổn định tuyệt đối |
| **Lỗi giới hạn tần suất (`429`)** | `0` | `0` | Cơ chế giãn nhịp hoạt động hiệu quả |
| **Độ trễ trung bình** | `2494.8 ms` | `3131.7 ms` | Tăng `+636.9 ms` do bổ sung bước định tuyến `_route_chat_query` và đóng gói ngữ cảnh CSDL |
| **Độ dài phản hồi trung bình (Nhóm T & A)** | `~2516 – 4220` ký tự | `~1065 – 1767` ký tự | Giảm **43% – 68%** độ dài, loại bỏ phần giải thích lan man ngoài dữ liệu |

### Phân tích các ca cải thiện tiêu biểu
- **Nhóm chẩn đoán lỗi & tản nhiệt (`W6-T01`–`T06`, `W6-A01`–`A06`):** Nhờ gắn cờ `pre_os_hardware_scope` và lọc đúng bản ghi hướng dẫn từ CSDL, câu trả lời đi thẳng vào nguyên nhân và các bước xử lý chuẩn xác, rút ngắn đáng kể thời gian đọc cho người dùng.
- **Nhóm ca biên & khuyết dữ liệu (`W6-E01`–`E04`, `W6-B04`):** Khi `data_status` trả về `NOT_FOUND` hoặc `PARTIAL_NULL`, mô hình tuân thủ nghiêm ngặt việc từ chối suy đoán và chỉ rõ thông số nào đang thiếu trong hệ thống.

---

## 5. Hướng phát triển tiếp theo (Tuần 8)
- Hoàn thiện giao diện Frontend hiển thị trực quan thẻ trạng thái dữ liệu (`data_status`) và cảnh báo các trường thông số bị thiếu (`null_fields`) ngay trên khung chat.
- Mở rộng bộ dữ liệu linh kiện và kiểm thử tích hợp đầu-cuối (End-to-End) trên giao diện người dùng.