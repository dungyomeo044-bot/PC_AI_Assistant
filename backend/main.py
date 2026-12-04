import re
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.database import check_db_health, fetch_table_rows
from backend.llm_service import ask_llm, generate_grounded_reply
from backend.schemas import (
    BuildRequest,
    ChatRequest,
    CompatibilityRequest,
    TroubleshootRequest,
)
from backend.services.build_service import recommend_pc_build
from backend.services.compatibility_service import check_pc_compatibility
from backend.services.context_builder import build_grounded_context
from backend.services.troubleshoot_service import diagnose_hardware_issue, get_cooling_guides

app = FastAPI(
    title="PC AI ASSISTANT API",
    description="Backend API tích hợp SQL, Python và LLM cho tư vấn cấu hình, tương thích, tản nhiệt và chẩn đoán lỗi PC",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract_budget_vnd(text: str) -> Optional[int]:
    lowered = text.lower()
    # Ví dụ: "3 triệu", "15tr", "20,5 triệu"
    m_trieu = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:triệu|tr)\b", lowered)
    if m_trieu:
        val = float(m_trieu.group(1).replace(",", "."))
        return int(val * 1_000_000)

    # Ví dụ: "3.000.000" hoặc "3000000" đi kèm đơn vị tiền / build
    m_vnd = re.search(r"(\d{1,3}(?:[.,]\d{3})+|\d{6,9})\s*(?:vnd|đ|vnđ)?", lowered)
    if m_vnd and any(k in lowered for k in ("triệu", "tr", "vnd", "đ", "vnđ", "ngân sách", "build")):
        digits = re.sub(r"[.,]", "", m_vnd.group(1))
        return int(digits)
    return None


def _route_chat_query(message: str) -> Dict[str, Any]:
    lowered = message.lower().strip()

    # 1. Luồng tư vấn cấu hình / ngân sách
    budget_vnd = _extract_budget_vnd(message)
    if any(k in lowered for k in ("build", "cấu hình", "ngân sách", "lắp pc", "dàn pc")):
        purpose = "office" if any(k in lowered for k in ("văn phòng", "office", "học tập")) else "gaming"
        if budget_vnd is not None:
            sql_res = recommend_pc_build(budget_vnd=budget_vnd, purpose=purpose)
            is_found = sql_res.get("status") == "ok"
            bundle = build_grounded_context(
                records=[sql_res] if is_found else [],
                filters_applied={"budget_vnd": budget_vnd, "purpose": purpose},
                rule_check={"budget_sufficient": is_found},
                explicit_missing=sql_res.get("missing_specs", []),
            )
            return generate_grounded_reply(
                task_name="PC Build Advisor (Tư vấn cấu hình PC theo ngân sách)",
                user_query=message,
                sql_result=bundle["sql_result"],
                context_meta=bundle["context_meta"],
            )

        bundle = build_grounded_context(
            records=[],
            filters_applied={"purpose": purpose},
            rule_check={"budget_provided": False},
            explicit_missing=["budget_vnd"],
        )
        return generate_grounded_reply(
            task_name="PC Build Advisor (Thiếu tiêu chí ngân sách)",
            user_query=message,
            sql_result=bundle["sql_result"],
            context_meta=bundle["context_meta"],
        )

    # 2. Luồng chẩn đoán lỗi / tản nhiệt / lắp ráp
    m_code = re.search(r"\b(post|beep|bíp|code|err|lỗi)[\s_-]*([a-z0-9-]+)?\b", lowered)
    if any(k in lowered for k in ("sập nguồn", "không lên hình", "nhiệt độ", "keo tản", "tản nhiệt", "lắp", "chẩn đoán", "lỗi")):
        symptom_key = m_code.group(0) if m_code else message
        try:
            sql_res = diagnose_hardware_issue(symptom_key)
        except Exception:
            sql_res = {}
        rows: List[Dict[str, Any]] = sql_res if isinstance(sql_res, list) else ([sql_res] if sql_res else [])
        bundle = build_grounded_context(
            records=rows,
            filters_applied={"symptom_query": symptom_key},
            rule_check={"pre_os_hardware_scope": True},
        )
        return generate_grounded_reply(
            task_name="Hardware Troubleshooter & Cooling Guide",
            user_query=message,
            sql_result=bundle["sql_result"],
            context_meta=bundle["context_meta"],
        )

    # 3. Các câu hỏi khác / ca biên / tương thích tự do -> vẫn qua generate_grounded_reply với context_meta rõ ràng
    bundle = build_grounded_context(
        records=[],
        filters_applied={"mode": "general_or_edge_case"},
        rule_check={"structured_record_matched": False},
    )
    return generate_grounded_reply(
        task_name="PC AI Assistant Grounded Q&A",
        user_query=message,
        sql_result=bundle["sql_result"],
        context_meta=bundle["context_meta"],
    )


@app.get("/health")
def health_check():
    try:
        db_info = check_db_health()
        return {"api_status": "ok", "database": db_info}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi kết nối CSDL: {e}")


@app.get("/api/components/{category}")
def get_components(category: str, limit: int = 20):
    try:
        items = fetch_table_rows(category, limit=limit)
        return {"category": category, "count": len(items), "items": items}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/test")
def test_chat(payload: ChatRequest):
    try:
        return _route_chat_query(payload.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi gọi LLM API: {e}")


@app.post("/api/build/recommend")
def api_recommend_build(payload: BuildRequest):
    try:
        sql_res = recommend_pc_build(budget_vnd=payload.budget_vnd, purpose=payload.purpose)
        is_found = sql_res.get("status") == "ok"
        bundle = build_grounded_context(
            records=[sql_res] if is_found else [],
            filters_applied={"budget_vnd": payload.budget_vnd, "purpose": payload.purpose},
            rule_check={"budget_sufficient": is_found},
            explicit_missing=sql_res.get("missing_specs", []),
        )
        llm_res = (
            generate_grounded_reply(
                task_name="PC Build Advisor (Tư vấn cấu hình PC theo ngân sách)",
                user_query=f"Tư vấn cấu hình {payload.purpose} trong ngân sách {payload.budget_vnd:,} VNĐ",
                sql_result=bundle["sql_result"],
                context_meta=bundle["context_meta"],
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "context_meta": bundle["context_meta"], "assistant": llm_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/compatibility/check")
def api_check_compatibility(payload: CompatibilityRequest):
    try:
        sql_res = check_pc_compatibility(
            cpu_q=payload.cpu,
            mb_q=payload.motherboard,
            ram_q=payload.ram,
            gpu_q=payload.gpu,
            case_q=payload.case,
            cooler_q=payload.cooler,
            psu_q=payload.psu,
        )
        rows = sql_res if isinstance(sql_res, list) else ([sql_res] if sql_res else [])
        bundle = build_grounded_context(
            records=rows,
            filters_applied={
                "cpu": payload.cpu,
                "motherboard": payload.motherboard,
                "ram": payload.ram,
                "gpu": payload.gpu,
                "case": payload.case,
                "cooler": payload.cooler,
                "psu": payload.psu,
            },
            rule_check=sql_res if isinstance(sql_res, dict) else {},
        )
        llm_res = (
            generate_grounded_reply(
                task_name="Compatibility Checker (Kiểm tra tương thích linh kiện)",
                user_query="Kiểm tra độ tương thích giữa các linh kiện đã chọn",
                sql_result=bundle["sql_result"],
                context_meta=bundle["context_meta"],
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "context_meta": bundle["context_meta"], "assistant": llm_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/cooling/guides")
def api_cooling_guides():
    try:
        return get_cooling_guides()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/troubleshoot/diagnose")
def api_troubleshoot_diagnose(payload: TroubleshootRequest):
    try:
        sql_res = diagnose_hardware_issue(payload.symptom_code)
        rows = sql_res if isinstance(sql_res, list) else ([sql_res] if sql_res else [])
        bundle = build_grounded_context(
            records=rows,
            filters_applied={"symptom_code": payload.symptom_code},
            rule_check={"pre_os_hardware_scope": True},
        )
        llm_res = (
            generate_grounded_reply(
                task_name="Hardware Troubleshooter (Chẩn đoán lỗi phần cứng trước HĐH)",
                user_query=f"Chẩn đoán và hướng dẫn xử lý mã lỗi {payload.symptom_code}",
                sql_result=bundle["sql_result"],
                context_meta=bundle["context_meta"],
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "context_meta": bundle["context_meta"], "assistant": llm_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))