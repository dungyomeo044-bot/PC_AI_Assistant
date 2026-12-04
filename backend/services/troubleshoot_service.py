from backend.database import get_troubleshooting_by_code, fetch_table_rows
from typing import Any, Dict, List, Optional
from backend.llm_service import generate_grounded_reply
from backend.services.context_builder import build_grounded_context

def diagnose_hardware_issue(symptom_code: str) -> dict:
    guide = get_troubleshooting_by_code(symptom_code)
    if not guide:
        available = [r["symptom_code"] for r in fetch_table_rows("troubleshooting_guides")]
        return {
            "status": "Chưa đủ dữ liệu để xác định",
            "message": f"Không tìm thấy mã triệu chứng '{symptom_code}'. Các mã hiện có: {available}"
        }
    return {"status": "ok", "guide": guide}


def get_cooling_guides() -> dict:
    guides = fetch_table_rows("cooling_assembly_guides")
    return {"status": "ok", "count": len(guides), "guides": guides}




def generate_grounded_troubleshoot_reply(
    user_query: str,
    guides: Optional[List[Dict[str, Any]]] = None,
    filters_applied: Optional[Dict[str, Any]] = None,
    rule_check: Optional[Dict[str, Any]] = None,
    explicit_missing: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Đóng gói dữ liệu hướng dẫn lắp ráp/tản nhiệt/chẩn đoán lỗi trước OS và gọi LLM."""
    rows = guides or []

    bundle = build_grounded_context(
        records=rows,
        filters_applied=filters_applied or {},
        rule_check=rule_check or {"pre_os_hardware_scope": True},
        explicit_missing=explicit_missing or [],
    )

    llm_resp = generate_grounded_reply(
        task_name="troubleshoot_or_assembly_guide",
        user_query=user_query,
        sql_result=bundle["sql_result"],
        context_meta=bundle["context_meta"],
    )

    return {
        "guides": rows,
        "context_meta": bundle["context_meta"],
        "llm": llm_resp,
    }