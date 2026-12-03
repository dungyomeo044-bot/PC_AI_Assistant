from fastapi import FastAPI, HTTPException
from backend.database import check_db_health, fetch_table_rows
from backend.llm_service import ask_llm, generate_grounded_reply
from backend.schemas import (
    ChatRequest,
    BuildRequest,
    CompatibilityRequest,
    TroubleshootRequest,
)
from backend.services.compatibility_service import check_pc_compatibility
from backend.services.build_service import recommend_pc_build
from backend.services.troubleshoot_service import diagnose_hardware_issue, get_cooling_guides

app = FastAPI(
    title="PC AI ASSISTANT API",
    description="Backend API tích hợp SQL, Python và LLM cho tư vấn cấu hình, tương thích, tản nhiệt và chẩn đoán lỗi PC",
    version="0.2.0",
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
        return ask_llm(payload.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi gọi LLM API: {e}")


@app.post("/api/build/recommend")
def api_recommend_build(payload: BuildRequest):
    try:
        sql_res = recommend_pc_build(budget_vnd=payload.budget_vnd, purpose=payload.purpose)
        llm_res = (
            generate_grounded_reply(
                task_name="PC Build Advisor (Tư vấn cấu hình PC theo ngân sách)",
                user_query=f"Tư vấn cấu hình {payload.purpose} trong ngân sách {payload.budget_vnd:,} VNĐ",
                sql_result=sql_res,
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "assistant": llm_res}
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
        llm_res = (
            generate_grounded_reply(
                task_name="Compatibility Checker (Kiểm tra tương thích linh kiện)",
                user_query="Kiểm tra độ tương thích giữa các linh kiện đã chọn",
                sql_result=sql_res,
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "assistant": llm_res}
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
        llm_res = (
            generate_grounded_reply(
                task_name="Hardware Troubleshooter (Chẩn đoán lỗi phần cứng trước HĐH)",
                user_query=f"Chẩn đoán và hướng dẫn xử lý mã lỗi {payload.symptom_code}",
                sql_result=sql_res,
            )
            if payload.use_llm
            else None
        )
        return {"data": sql_res, "assistant": llm_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)