# PC AI ASSISTANT

Ứng dụng Web Chatbot hỗ trợ tư vấn cấu hình, kiểm tra tương thích linh kiện, hướng dẫn tản nhiệt/lắp ráp và chẩn đoán lỗi phần cứng PC trước khi vào hệ điều hành. Hệ thống kết hợp cơ sở dữ liệu quan hệ PostgreSQL, logic kiểm tra định lượng bằng Python và mô hình ngôn ngữ lớn (Gemini API) theo nguyên tắc chống bịa đặt dữ liệu (*anti-hallucination*).

## Kiến trúc & Công nghệ
- **Frontend MVP:** Giao diện Web Chatbot (`frontend/index.html`) kết nối trực tiếp Backend, hỗ trợ kịch bản mẫu nhanh, kiểm tra tương thích tùy chỉnh, trạng thái chờ/lỗi, lịch sử hội thoại và xem dữ liệu đối chiếu từ SQL/Python.
- **Backend API:** Python FastAPI (`backend/main.py`, `backend/services/`, `backend/llm_service.py`) chạy qua Uvicorn (`[http://127.0.0.1:8000](http://127.0.0.1:8000)`) với cấu hình biến môi trường `.env` và `CORSMiddleware`.
- **Cơ sở dữ liệu:** PostgreSQL (`pc_ai_assistant`, cổng `6666`) gồm 11 bảng (8 bảng linh kiện, `compatibility_rules`, `cooling_assembly_guides`, `troubleshooting_guides`).
- **Mô hình AI:** Google Gemini (`gemini-3.5-flash-lite`) qua SDK `google-genai`, chỉ diễn giải trên dữ liệu đã truy xuất/kiểm chứng và trả về `"Chưa đủ dữ liệu để xác định"` khi thiếu thông tin.

## Cấu trúc thư mục chính
- `docs/`: Tài liệu phân tích khởi động dự án.
- `database/`: Schema SQL, index và script nạp dữ liệu (`import_data.py`).
- `data/`: Dữ liệu CSV cho 11 bảng (bao gồm cả trường hợp khuyết dữ liệu `NULL` để kiểm thử biên).
- `backend/`: Mã nguồn FastAPI, truy vấn SQL, logic nghiệp vụ Python và tích hợp LLM (`Prompt v2`).
- `frontend/`: Giao diện Web Chatbot bản MVP (`index.html`).
- `tests/`: Bộ 32 test cases chuẩn (`week6_test_cases.json`), script đánh giá (`run_eval.py`) và kết quả `v1`/`v2` (`eval_results_v1.json`, `eval_results_v2.json`).
- `.env.example`: Mẫu biến môi trường (không chứa khóa bí mật thật).
- `.gitignore`: Loại trừ file nhạy cảm (`.env`, `__pycache__`, cache, v.v.).

## Hướng dẫn dựng lại và chạy hệ thống

### Bước 1: Cấu hình biến môi trường
Tạo file `.env` từ `.env.example` và điền thông tin kết nối PostgreSQL (`port 6666`, `dbname pc_ai_assistant`) cùng `GEMINI_API_KEY`.

### Bước 2: Dựng CSDL & nạp dữ liệu PostgreSQL
1. Chạy file schema SQL để tạo bảng và index trên CSDL `pc_ai_assistant` (cổng `6666`).
2. Nạp dữ liệu bằng script:
   ```powershell
   python database/import_data.py
