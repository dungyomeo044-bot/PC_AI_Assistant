from typing import Any, Dict, List
from backend.database import fetch_table_rows
from backend.llm_service import generate_grounded_reply
from backend.services.context_builder import build_grounded_context


def recommend_pc_build(budget_vnd: int, purpose: str = "gaming") -> dict:
    cpus = sorted(fetch_table_rows("cpus"), key=lambda x: x["price_vnd"])
    mbs = sorted(fetch_table_rows("motherboards"), key=lambda x: x["price_vnd"])
    rams = sorted(fetch_table_rows("rams"), key=lambda x: x["price_vnd"])
    gpus = sorted(fetch_table_rows("gpus"), key=lambda x: x["price_vnd"])
    ssds = sorted(fetch_table_rows("ssds"), key=lambda x: x["price_vnd"])
    psus = sorted(fetch_table_rows("psus"), key=lambda x: x["price_vnd"])
    cases = sorted(fetch_table_rows("cases"), key=lambda x: x["price_vnd"])

    best_build = None
    best_total = 0

    for cpu in cpus:
        for mb in mbs:
            if cpu["socket"] != mb["socket"]:
                continue
            for ram in rams:
                if ram["ram_type"].upper() != mb["ram_type"].upper():
                    continue
                for gpu in gpus:
                    for ssd in ssds:
                        for psu in psus:
                            req_w = max(cpu["tdp_w"] + gpu["tdp_w"] + 100, gpu.get("recommended_psu_w") or 0)
                            if psu["wattage_w"] < req_w:
                                continue
                            for case in cases:
                                if (gpu.get("length_mm") or 0) > (case.get("max_gpu_length_mm") or 0):
                                    continue
                                total = (
                                    cpu["price_vnd"] + mb["price_vnd"] + ram["price_vnd"]
                                    + gpu["price_vnd"] + ssd["price_vnd"] + psu["price_vnd"] + case["price_vnd"]
                                )
                                if total <= budget_vnd and total > best_total:
                                    best_total = total
                                    best_build = {
                                        "cpu": cpu, "motherboard": mb, "ram": ram,
                                        "gpu": gpu, "ssd": ssd, "psu": psu, "case": case
                                    }

    if not best_build:
        return {
            "status": "Chưa đủ dữ liệu để xác định",
            "message": f"Không tìm thấy bộ linh kiện tương thích đầy đủ trong ngân sách {budget_vnd:,} VNĐ từ dữ liệu hiện có.",
            "budget_vnd": budget_vnd,
            "purpose": purpose,
        }

    # Ghi nhận các trường kích thước bị NULL (nếu có) trên cấu hình được chọn
    missing_specs: List[str] = []
    if best_build["gpu"].get("length_mm") is None:
        missing_specs.append("gpu.length_mm")
    if best_build["case"].get("max_gpu_length_mm") is None:
        missing_specs.append("case.max_gpu_length_mm")

    return {
        "status": "ok",
        "purpose": purpose,
        "budget_vnd": budget_vnd,
        "total_price_vnd": best_total,
        "remaining_vnd": budget_vnd - best_total,
        "missing_specs": missing_specs,
        "components": {
            k: {"id": v[list(v.keys())[0]], "name": v["name"], "price_vnd": v["price_vnd"]}
            for k, v in best_build.items()
        },
    }


def generate_grounded_build_reply(user_query: str, budget_vnd: int, purpose: str = "gaming") -> Dict[str, Any]:
    """Đóng gói kết quả recommend_pc_build với context_meta và gọi LLM theo Prompt v2."""
    build_data = recommend_pc_build(budget_vnd=budget_vnd, purpose=purpose)
    is_found = build_data.get("status") == "ok"
    matched_rows = [build_data] if is_found else []

    bundle = build_grounded_context(
        records=matched_rows,
        filters_applied={"budget_vnd": budget_vnd, "purpose": purpose},
        rule_check={
            "budget_sufficient": is_found,
            "socket_ram_psu_case_checked": True,
        },
        explicit_missing=build_data.get("missing_specs", []),
    )

    llm_resp = generate_grounded_reply(
        task_name="build_pc_by_budget",
        user_query=user_query,
        sql_result=bundle["sql_result"],
        context_meta=bundle["context_meta"],
    )

    return {
        "build_data": build_data,
        "context_meta": bundle["context_meta"],
        "llm": llm_resp,
    }