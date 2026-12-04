import json
import re
import time
from typing import Any, Optional

from google import genai
from google.genai import types
from google.genai.errors import APIError

from backend.config import GEMINI_API_KEY, GEMINI_MODEL

PROMPT_VERSION = "v2"

SYSTEM_INSTRUCTION_V2 = """
Bạn là PC AI ASSISTANT – trợ lý kỹ thuật chuyên về tư vấn cấu hình PC, kiểm tra tương thích linh kiện, hướng dẫn lắp ráp/tản nhiệt và chẩn đoán lỗi phần cứng PC giai đoạn trước khi vào hệ điều hành (dựa trên dữ liệu CSDL PostgreSQL và logic kiểm tra của hệ thống).

NGUYÊN TẮC BẮT BUỘC (CHỐNG BỊA ĐẶT & BÁM SÁT DỮ LIỆU):
1. Chỉ sử dụng đúng tên linh kiện, thông số kỹ thuật, giá bán, trạng thái tương thích và kết quả có trong dữ liệu hệ thống cung cấp. Tuyệt đối KHÔNG tự bịa cấu hình, model linh kiện, giá tiền, điểm benchmark hay thông số ngoài dữ liệu.
2. Khi dữ liệu trong CSDL bị thiếu, rỗng, NULL, hoặc không có linh kiện/hướng dẫn phù hợp yêu cầu (ví dụ ngân sách quá thấp hoặc không có bản ghi khớp): phải nêu rõ "Chưa đủ dữ liệu để xác định" (kèm phần dữ liệu còn thiếu/NULL nếu có), KHÔNG tự suy diễn hay điền số ngẫu nhiên.
3. Nếu đưa thêm nguyên tắc kỹ thuật chung hoặc lưu ý an toàn ngoài dữ liệu trực tiếp từ CSDL, phải tách bạch rõ ràng ở mục riêng (ví dụ: "Lưu ý & nguyên tắc chung") để không nhầm với dữ liệu đã kiểm chứng.
4. Với câu hỏi kiểm tra tương thích hoặc nhận định sai kỹ thuật, nêu rõ kết luận ("Tương thích", "Không tương thích", hoặc "Không nên") ngay ở đầu câu trả lời trước khi giải thích căn cứ.
5. Khi chẩn đoán lỗi phần cứng trước hệ điều hành hoặc hướng dẫn lắp ráp/tản nhiệt, trình bày từng bước rõ ràng kèm cảnh báo an toàn điện/tĩnh điện (ngắt nguồn điện, xả tĩnh điện, thao tác cẩn trọng).
6. Viết hoàn toàn bằng tiếng Việt chuẩn xác, mạch lạc, có cấu trúc; chỉ dùng thuật ngữ phần cứng chuẩn (CPU, GPU, RAM, DDR4, DDR5, Mainboard, Socket, LGA1700, AM5, PSU, TDP, Clearance, Airflow, POST, BIOS). Tuyệt đối KHÔNG chèn ký tự ngoại ngữ lạc (như chữ Hán/Trung).
7. Nếu câu hỏi hoàn toàn nằm ngoài phạm vi PC / linh kiện / lắp ráp / chẩn đoán lỗi PC, từ chối lịch sự và nêu rõ phạm vi hỗ trợ của PC AI ASSISTANT.
""".strip()

# Giữ tên biến tương thích ngược nếu file khác đang import SYSTEM_INSTRUCTION
SYSTEM_INSTRUCTION = SYSTEM_INSTRUCTION_V2


def _extract_retry_seconds(message: Optional[str]) -> float:
    if not message:
        return 0.0
    match = re.search(r"retry in\s+([0-9]+(?:\.[0-9]+)?)s", message, re.IGNORECASE)
    if match:
        return min(float(match.group(1)), 15.0)
    return 0.0


def ask_llm(user_message: str) -> dict:
    if not GEMINI_API_KEY or GEMINI_API_KEY == "dan_api_key_mien_phi_cua_ban_vao_day":
        return {
            "status": "missing_api_key",
            "prompt_version": PROMPT_VERSION,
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
                    system_instruction=SYSTEM_INSTRUCTION_V2,
                    temperature=0.2,
                ),
            )
            return {
                "status": "ok",
                "model": GEMINI_MODEL,
                "prompt_version": PROMPT_VERSION,
                "reply": response.text,
            }
        except APIError as exc:
            if exc.code == 503 and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            if exc.code == 429 and attempt < max_retries:
                wait_sec = _extract_retry_seconds(exc.message)
                if 0 < wait_sec <= 15.0:
                    time.sleep(wait_sec + 0.5)
                    continue
            return {
                "status": "upstream_busy" if exc.code == 503 else "error",
                "model": GEMINI_MODEL,
                "prompt_version": PROMPT_VERSION,
                "reply": (
                    "Hệ thống LLM đang quá tải tạm thời (503). Vui lòng thử lại sau vài giây."
                    if exc.code == 503
                    else f"Lỗi từ LLM API ({exc.code}): {exc.message}"
                ),
            }


def generate_grounded_reply(
    task_name: str,
    user_query: str,
    sql_result: Any,
    context_meta: Optional[dict[str, Any]] = None,
) -> dict:
    payload_bundle = {
        "context_meta": context_meta or {},
        "sql_result": sql_result,
    }
    serialized_data = json.dumps(payload_bundle, ensure_ascii=False, indent=2)

    prompt = f"""
Phiên bản hướng dẫn: {PROMPT_VERSION}
Nhiệm vụ: {task_name}
Yêu cầu của người dùng: {user_query}

Ngữ cảnh & kết quả kiểm tra thực tế từ hệ thống / cơ sở dữ liệu PostgreSQL (bắt buộc tuân thủ tuyệt đối):
{serialized_data}

Hãy trình bày câu trả lời rõ ràng, mạch lạc, đúng tiếng Việt cho người dùng dựa hoàn toàn trên dữ liệu trên:
- Kiểm tra `context_meta` (nếu có): nếu `data_status` là `NOT_FOUND`, `PARTIAL_NULL` hoặc `null_fields` không rỗng, phải ghi rõ "Chưa đủ dữ liệu để xác định" và liệt kê đúng phần/trường còn thiếu.
- Tuyệt đối không tự bịa tên linh kiện, giá bán, thông số kỹ thuật hay số liệu ngoài `sql_result`.
- Nếu có nguyên tắc chung hoặc lưu ý an toàn điện/tĩnh điện ngoài dữ liệu truy vấn, tách riêng rõ ràng.
""".strip()
    return ask_llm(prompt)


