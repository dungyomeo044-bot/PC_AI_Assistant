from backend.database import get_component_by_id_or_name, fetch_table_rows
from typing import Any, Dict, List, Optional
from backend.llm_service import generate_grounded_reply
from backend.services.context_builder import build_grounded_context

def check_pc_compatibility(
    cpu_q: str | None = None,
    mb_q: str | None = None,
    ram_q: str | None = None,
    gpu_q: str | None = None,
    case_q: str | None = None,
    cooler_q: str | None = None,
    psu_q: str | None = None,
) -> dict:
    cpu = get_component_by_id_or_name("cpus", cpu_q) if cpu_q else None
    mb = get_component_by_id_or_name("motherboards", mb_q) if mb_q else None
    ram = get_component_by_id_or_name("rams", ram_q) if ram_q else None
    gpu = get_component_by_id_or_name("gpus", gpu_q) if gpu_q else None
    case = get_component_by_id_or_name("cases", case_q) if case_q else None
    cooler = get_component_by_id_or_name("coolers", cooler_q) if cooler_q else None
    psu = get_component_by_id_or_name("psus", psu_q) if psu_q else None

    checks = []

    # 1. CPU vs Mainboard (Socket)
    if cpu and mb:
        if cpu["socket"] == mb["socket"]:
            checks.append({
                "pair": "CPU - Mainboard",
                "status": "Tương thích",
                "detail": f"{cpu['name']} ({cpu['socket']}) khớp socket với {mb['name']} ({mb['socket']})."
            })
        else:
            checks.append({
                "pair": "CPU - Mainboard",
                "status": "Không tương thích",
                "detail": f"Lệch socket: {cpu['name']} dùng {cpu['socket']}, trong khi {mb['name']} dùng {mb['socket']}."
            })

    # 2. RAM vs Mainboard (DDR4 / DDR5)
    if ram and mb:
        if ram["ram_type"].upper() == mb["ram_type"].upper():
            checks.append({
                "pair": "RAM - Mainboard",
                "status": "Tương thích",
                "detail": f"{ram['name']} ({ram['ram_type']}) tương thích với {mb['name']} (hỗ trợ {mb['ram_type']})."
            })
        else:
            checks.append({
                "pair": "RAM - Mainboard",
                "status": "Không tương thích",
                "detail": f"Lệch chuẩn RAM: {ram['name']} là {ram['ram_type']}, Mainboard {mb['name']} chỉ hỗ trợ {mb['ram_type']}."
            })

    # 3. GPU vs Case (Chiều dài mm)
    if gpu and case:
        gpu_len = gpu.get("length_mm")
        max_gpu = case.get("max_gpu_length_mm")
        if gpu_len is None or max_gpu is None:
            checks.append({
                "pair": "GPU - Case",
                "status": "Chưa đủ dữ liệu để xác định",
                "detail": f"Thiếu thông số chiều dài GPU ({gpu_len} mm) hoặc chiều dài GPU tối đa của Case ({max_gpu} mm)."
            })
        elif gpu_len <= max_gpu:
            checks.append({
                "pair": "GPU - Case",
                "status": "Tương thích",
                "detail": f"{gpu['name']} dài {gpu_len} mm <= giới hạn {max_gpu} mm của {case['name']}."
            })
        else:
            checks.append({
                "pair": "GPU - Case",
                "status": "Không tương thích",
                "detail": f"{gpu['name']} dài {gpu_len} mm vượt quá giới hạn tối đa {max_gpu} mm của {case['name']}."
            })

    # 4. Cooler vs Case (Chiều cao tản khí mm - xử lý NULL minh bạch)
    # 4. Cooler vs Case (Chiều cao tản nhiệt mm - xử lý NULL minh bạch)
    if cooler and case:
        c_height = cooler.get("height_mm")
        max_h = case.get("max_cooler_height_mm")
        if c_height is None or max_h is None:
            checks.append({
                "pair": "Cooler - Case",
                "status": "Chưa đủ dữ liệu để xác định",
                "detail": (
                    f"Chưa đủ dữ liệu để xác định chiều cao tản nhiệt tối đa của case '{case['name']}' ({max_h}) "
                    f"hoặc chiều cao tản nhiệt '{cooler['name']}' ({c_height})."
                )
            })
        elif c_height <= max_h:
            checks.append({
                "pair": "Cooler - Case",
                "status": "Tương thích",
                "detail": f"Tản nhiệt {cooler['name']} cao {c_height} mm <= giới hạn {max_h} mm của {case['name']}."
            })
        else:
            checks.append({
                "pair": "Cooler - Case",
                "status": "Không tương thích",
                "detail": f"Tản nhiệt {cooler['name']} cao {c_height} mm vượt quá giới hạn {max_h} mm của {case['name']}."
            })

    # 5. PSU vs Tổng công suất (CPU TDP + GPU TDP + 100W hệ thống)
    if psu and (cpu or gpu):
        cpu_tdp = cpu.get("tdp_w", 0) if cpu else 0
        gpu_tdp = gpu.get("tdp_w", 0) if gpu else 0
        rec_w = gpu.get("recommended_psu_w", 0) if gpu else 0
        estimated_load = cpu_tdp + gpu_tdp + 100
        required_w = max(estimated_load, rec_w)
        psu_w = psu.get("wattage_w", 0)
        if psu_w >= required_w:
            checks.append({
                "pair": "PSU - Công suất hệ thống",
                "status": "Tương thích",
                "detail": f"Nguồn {psu['name']} ({psu_w}W) đáp ứng mức khuyến nghị tối thiểu {required_w}W."
            })
        else:
            checks.append({
                "pair": "PSU - Công suất hệ thống",
                "status": "Không tương thích",
                "detail": f"Nguồn {psu['name']} ({psu_w}W) thấp hơn mức khuyến nghị tối thiểu {required_w}W."
            })

    # Tổng hợp trạng thái chung
    statuses = [c["status"] for c in checks]
    if not checks:
        overall = "Chưa đủ dữ liệu để xác định"
    elif "Không tương thích" in statuses:
        overall = "Không tương thích"
    elif "Chưa đủ dữ liệu để xác định" in statuses:
        overall = "Chưa đủ dữ liệu để xác định"
    else:
        overall = "Tương thích"

    rules_ref = fetch_table_rows("compatibility_rules", limit=10)
    return {
        "overall_status": overall,
        "matched_components": {
            "cpu": cpu["name"] if cpu else None,
            "motherboard": mb["name"] if mb else None,
            "ram": ram["name"] if ram else None,
            "gpu": gpu["name"] if gpu else None,
            "case": case["name"] if case else None,
            "cooler": cooler["name"] if cooler else None,
            "psu": psu["name"] if psu else None,
        },
        "checks": checks,
        "rules_count": len(rules_ref),
    }
def generate_grounded_compatibility_reply(
    user_query: str,
    check_result: Dict[str, Any],
    records: Optional[List[Dict[str, Any]]] = None,
    filters_applied: Optional[Dict[str, Any]] = None,
    explicit_missing: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Đóng gói kết quả kiểm tra tương thích + ngữ cảnh NULL/filter rồi gọi LLM."""
    rows = records if records is not None else ([check_result] if check_result else [])

    bundle = build_grounded_context(
        records=rows,
        filters_applied=filters_applied or {},
        rule_check=check_result,
        explicit_missing=explicit_missing or [],
    )

    llm_resp = generate_grounded_reply(
        task_name="check_component_compatibility",
        user_query=user_query,
        sql_result=bundle["sql_result"],
        context_meta=bundle["context_meta"],
    )

    return {
        "check_result": check_result,
        "context_meta": bundle["context_meta"],
        "llm": llm_resp,
    }