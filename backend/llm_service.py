import time
from google import genai
from google.genai import types
from google.genai.errors import APIError
from backend.config import GEMINI_API_KEY, GEMINI_MODEL
import json
SYSTEM_INSTRUCTION = """
Bạn là PC AI ASSISTANT – trợ lý tư vấn lắp ráp, kiểm tra tương thích, tản nhiệt và chẩn đoán lỗi phần cứng PC.
Nguyên tắc bắt buộc:
1. Không tự bịa thông số kỹ thuật hoặc giá bán. Nếu thiếu dữ liệu xác thực, phải trả lời rõ: "Chưa đủ dữ liệu để xác định".
2. Khi chẩn đoán lỗi phần cứng trước hệ điều hành, luôn hướng dẫn kiểm tra từng bước kèm cảnh báo an toàn điện/tĩnh điện.
3. Trả lời ngắn gọn, rõ ràng, có cấu trúc bằng tiếng Việt.
"""


def ask_llm(user_message: str) -> dict:
    if not GEMINI_API_KEY or GEMINI_API_KEY == "dan_api_key_mien_phi_cua_ban_vao_day":
        return {
            "status": "missing_api_key",
            "reply": "Chưa cấu hình GEMINI_API_KEY trong file .env.",
        }

    client = genai.Client(api_key=GEMINI_API_KEY)
    max_retries = 2

    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=user_message,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.2,
                ),
            )
            return {
                "status": "ok",
                "model": GEMINI_MODEL,
                "reply": response.text,
            }
        except APIError as exc:
            if exc.code == 503 and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            return {
                "status": "upstream_busy" if exc.code == 503 else "error",
                "model": GEMINI_MODEL,
                "reply": (
                    "Hệ thống LLM đang quá tải tạm thời (503). Vui lòng thử lại sau vài giây."
                    if exc.code == 503
                    else f"Lỗi từ LLM API ({exc.code}): {exc.message}"
                ),
            }
        

def generate_grounded_reply(task_name: str, user_query: str, sql_result: dict) -> dict:
    prompt = f"""
Nhiệm vụ: {task_name}
Yêu cầu của người dùng: {user_query}

Dữ liệu và kết quả kiểm tra thực tế từ cơ sở dữ liệu PostgreSQL (bắt buộc tuân thủ tuyệt đối):
{json.dumps(sql_result, ensure_ascii=False, indent=2)}

Hãy trình bày câu trả lời rõ ràng, mạch lạc cho người dùng dựa hoàn toàn trên dữ liệu trên. Không được tự thêm thông số kỹ thuật hay giá ngoài dữ liệu đã cung cấp.
"""
    return ask_llm(prompt)