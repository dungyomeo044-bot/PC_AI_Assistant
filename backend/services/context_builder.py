from typing import Any, Dict, List, Optional


def detect_null_fields(records: List[Dict[str, Any]]) -> List[str]:
    """Liệt kê các cặp <tên_bảng/tên_cột> đang có giá trị None hoặc chuỗi rỗng."""
    missing: List[str] = []
    for idx, row in enumerate(records):
        if not isinstance(row, dict):
            continue
        for key, val in row.items():
            if val is None or (isinstance(val, str) and val.strip() == ""):
                missing.append(f"records[{idx}].{key}")
    return missing


def build_grounded_context(
    records: Optional[List[Dict[str, Any]]] = None,
    filters_applied: Optional[Dict[str, Any]] = None,
    rule_check: Optional[Dict[str, Any]] = None,
    explicit_missing: Optional[List[str]] = None,
) -> Dict[str, Any]:
    rows = records or []
    null_fields = detect_null_fields(rows)
    if explicit_missing:
        for item in explicit_missing:
            if item not in null_fields:
                null_fields.append(item)

    if not rows:
        data_status = "NOT_FOUND"
    elif null_fields:
        data_status = "PARTIAL_NULL"
    else:
        data_status = "FOUND"

    return {
        "context_meta": {
            "data_status": data_status,
            "record_count": len(rows),
            "filters_applied": filters_applied or {},
            "null_fields": null_fields,
            "rule_check": rule_check or {},
        },
        "sql_result": rows,
    }