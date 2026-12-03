from backend.database import get_troubleshooting_by_code, fetch_table_rows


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