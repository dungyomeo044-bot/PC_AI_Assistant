# PC AI ASSISTANT

Ứng dụng Web Chatbot hỗ trợ tư vấn cấu hình, kiểm tra tương thích linh kiện, hướng dẫn tản nhiệt/lắp ráp và chẩn đoán lỗi phần cứng PC trước khi vào hệ điều hành. Hệ thống kết hợp cơ sở dữ liệu quan hệ PostgreSQL, logic kiểm tra định lượng bằng Python và mô hình ngôn ngữ lớn (Gemini API) theo nguyên tắc chống bịa đặt dữ liệu (*anti-hallucination*).

## Kiến trúc & Công nghệ
- **Frontend MVP:** Giao diện Web Chatbot (`frontend/index.html`) kết nối trực tiếp Backend, hỗ trợ kịch bản mẫu nhanh, kiểm tra tương thích tùy chỉnh, trạng thái chờ/lỗi, lịch sử hội thoại và xem dữ liệu đối chiếu từ SQL/Python.
- **Backend API:** Python FastAPI (`backend/main.py`, `backend/services/`, `backend/llm_service.py`) chạy qua Uvicorn (`http://127.0.0.1:8000`) với bộ điều phối `_route_chat_query`, đóng gói ngữ cảnh `context_meta` (`backend/services/context_builder.py`), cấu hình biến môi trường `.env` và `CORSMiddleware`.
- **Cơ sở dữ liệu:** PostgreSQL (`pc_ai_assistant`, cổng `6666`) gồm 11 bảng (8 bảng linh kiện, `compatibility_rules`, `cooling_assembly_guides`, `troubleshooting_guides`).
- **Mô hình AI:** Google Gemini qua SDK `google-genai` (`Prompt v2` & `generate_grounded_reply`), chỉ diễn giải trên dữ liệu đã truy xuất/kiểm chứng và trả về `"Chưa đủ dữ liệu để xác định"` khi thiếu bản ghi hoặc khuyết thông tin (`NULL`).

## Cấu trúc thư mục chính
- `docs/`: Tài liệu phân tích, thiết kế và báo cáo tiến độ các tuần.
- `database/`: Schema SQL, index và script nạp dữ liệu (`import_data.py`).
- `data/`: Dữ liệu CSV cho 11 bảng (bao gồm cả trường hợp khuyết dữ liệu `NULL` để kiểm thử biên).
- `backend/`: Mã nguồn FastAPI, truy vấn SQL, logic nghiệp vụ Python (`build_service.py`, `compatibility_service.py`, `troubleshoot_service.py`, `context_builder.py`) và tích hợp LLM (`llm_service.py`).
- `frontend/`: Giao diện Web Chatbot bản MVP (`index.html`).
- `tests/`: Bộ 32 test cases chuẩn (`week6_test_cases.json`), script đánh giá (`run_eval.py`) và kết quả `v1`/`v2`/`v2_1` (`eval_results_v1.json`, `eval_results_v2.json`, `eval_results_v2_1.json`).
- `.env.example`: Mẫu biến môi trường (không chứa khóa bí mật thật).
- `.gitignore`: Loại trừ file nhạy cảm (`.env`, `__pycache__`, cache, v.v.).

## Kết quả đánh giá nhanh (`v2` vs `v2_1`)
- **Độ ổn định:** `32/32 ok`, `0` lỗi `429` ở cả hai bản (`--sleep 4.5`).
- **Độ trễ trung bình:** `2494.8 ms` (`v2`) so với `3131.7 ms` (`v2_1`).
- **Ngữ cảnh & độ cô đọng:** Bản `v2_1` bổ sung `context_meta` (`data_status`, `filters_applied`, `null_fields`, `rule_check`), giúp câu trả lời bám sát dữ liệu truy xuất và gọn hơn rõ rệt ở các nhóm hướng dẫn/chẩn đoán (`W6-T01`–`T06`, `W6-A01`–`A06`).

## Hướng dẫn đẩy code lên GitHub
Kiểm tra trạng thái repository, commit các thay đổi của Tuần 7 và đẩy lên nhánh main:
```powershell
git status
git add .
git commit -m "Nội dung commit viết ở đây"
git push origin main
```
## Hướng dẫn dựng lại và chạy hệ thống

### Bước 1: Cấu hình biến môi trường
Tạo file `.env` từ `.env.example` và điền thông tin kết nối PostgreSQL (`port 6666`, `dbname pc_ai_assistant`) cùng khóa Gemini API.

### Bước 2: Dựng CSDL & nạp dữ liệu PostgreSQL
1. Chạy file schema SQL để tạo bảng và index trên CSDL `pc_ai_assistant` (cổng `6666`).
2. Nạp dữ liệu bằng script:
   ```powershell
   python database/import_data.py
### Bước 3: Khởi chạy Backend & đánh giá hồi quy
1. Chạy server FastAPI (ở terminal 1):
```powershell
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
2. Kiểm tra nhanh /health và chạy bộ 32 test cases bản v2_1 (ở terminal 2):
```powershell
Invoke-RestMethod -Uri "[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)"
   python tests/run_eval.py --tag v2_1 --sleep 4.5
   ```
