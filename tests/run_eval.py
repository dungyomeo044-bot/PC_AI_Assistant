import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import urllib.error
import urllib.request


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CASES_PATH = BASE_DIR / "tests" / "week6_test_cases.json"


def post_json(url: str, payload: Dict[str, Any], timeout: float = 90.0) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else {}


def detect_chat_endpoint(base_url: str) -> str:
    """Ưu tiên /api/chat/test (đã xác nhận hoạt động ở v1), sau đó dò tự động."""
    preferred = "/api/chat/test"
    try:
        post_json(f"{base_url.rstrip('/')}{preferred}", {"message": "ping", "query": "ping"}, timeout=4.0)
        return preferred
    except urllib.error.HTTPError as e:
        if e.code in (400, 405, 422):
            return preferred
    except Exception:
        pass

    openapi_url = f"{base_url.rstrip('/')}/openapi.json"
    try:
        with urllib.request.urlopen(openapi_url, timeout=5.0) as resp:
            spec = json.loads(resp.read().decode("utf-8"))
            paths = list(spec.get("paths", {}).keys())
            for p in paths:
                if any(k in p.lower() for k in ("chat", "ask", "query", "assistant")):
                    if "post" in spec["paths"][p]:
                        return p
    except Exception:
        pass

    return preferred


def call_query(base_url: str, endpoint: str, query_text: str, category: str) -> Any:
    url = f"{base_url.rstrip('/')}{endpoint}"
    payload_variants = [
        {"message": query_text, "query": query_text, "category": category},
        {"query": query_text, "category": category},
        {"message": query_text},
        {"question": query_text},
    ]
    last_err: Optional[Exception] = None
    for payload in payload_variants:
        try:
            return post_json(url, payload, timeout=90.0)
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code not in (404, 422):
                raise
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Không gọi được endpoint {url}: {last_err}")


def extract_answer_text(resp_obj: Any) -> str:
    if isinstance(resp_obj, str):
        return resp_obj
    if isinstance(resp_obj, dict):
        for key in ("reply", "answer", "response", "message", "result", "content", "output"):
            val = resp_obj.get(key)
            if isinstance(val, str) and val.strip():
                return val
        return json.dumps(resp_obj, ensure_ascii=False, indent=2)
    return str(resp_obj)


def is_rate_limited(raw_resp: Any, answer_text: str) -> bool:
    if isinstance(raw_resp, dict) and raw_resp.get("status") == "error":
        msg = str(raw_resp.get("reply", ""))
        if "429" in msg or "quota" in msg.lower() or "rate" in msg.lower():
            return True
    lower_ans = answer_text.lower()
    return "(429)" in lower_ans or "quota exceeded" in lower_ans or "rate limit" in lower_ans


def compare_with_v1(v2_summary: Dict[str, Any]) -> None:
    v1_path = BASE_DIR / "tests" / "eval_results_v1.json"
    if not v1_path.exists():
        return
    v1_data = json.loads(v1_path.read_text(encoding="utf-8"))
    v1_results = {item["id"]: item for item in v1_data.get("results", [])}
    v2_results = v2_summary.get("results", [])

    v1_ok = sum(1 for r in v1_results.values() if r.get("status") == "ok")
    v2_ok = sum(1 for r in v2_results if r.get("status") == "ok")
    v2_429 = sum(1 for r in v2_results if r.get("status") == "rate_limited")

    print("\n--- SO SÁNH NHANH V1 vs V2 ---")
    print(f"Tổng số câu: {len(v2_results)}")
    print(f"v1 phản hồi ok (không 429/lỗi): {v1_ok}/{len(v1_results)}")
    print(f"v2 phản hồi ok (không 429/lỗi): {v2_ok}/{len(v2_results)} (rate_limited 429: {v2_429})")

    changed = 0
    for r2 in v2_results:
        r1 = v1_results.get(r2["id"])
        if r1 and (r1.get("answer") or "").strip() != (r2.get("answer") or "").strip():
            changed += 1
    print(f"Số câu có nội dung phản hồi thay đổi giữa v1 và v2: {changed}/{len(v2_results)}")


def run_evaluation(base_url: str, cases_path: Path, tag: str, sleep_sec: float) -> Path:
    cases: List[Dict[str, Any]] = json.loads(cases_path.read_text(encoding="utf-8"))
    endpoint = detect_chat_endpoint(base_url)
    print(f"[INFO] Đang chạy {len(cases)} test cases qua {base_url}{endpoint} (tag={tag}, sleep={sleep_sec}s)...")

    results: List[Dict[str, Any]] = []
    ok_count = 0
    rate_limited_count = 0

    for idx, case in enumerate(cases, start=1):
        cid = case["id"]
        cat = case["category"]
        query = case["query"]
        t0 = time.perf_counter()
        status = "ok"
        error_msg = None
        raw_resp: Any = None
        answer_text = ""

        try:
            raw_resp = call_query(base_url, endpoint, query, cat)
            answer_text = extract_answer_text(raw_resp)
            if not answer_text.strip():
                status = "empty_response"
            elif is_rate_limited(raw_resp, answer_text):
                status = "rate_limited"
                rate_limited_count += 1
            else:
                ok_count += 1
        except Exception as exc:
            status = "error"
            error_msg = str(exc)

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        print(f"  [{idx:02d}/{len(cases)}] {cid} ({cat}) -> {status} ({elapsed_ms} ms)")

        results.append(
            {
                "id": cid,
                "category": cat,
                "query": query,
                "expected_notes": case.get("expected_notes", ""),
                "status": status,
                "elapsed_ms": elapsed_ms,
                "error": error_msg,
                "answer": answer_text,
                "raw_response": raw_resp,
                "manual_pass": None,
                "reviewer_notes": "",
            }
        )

        if sleep_sec > 0 and idx < len(cases):
            time.sleep(sleep_sec)

    out_path = BASE_DIR / "tests" / f"eval_results_{tag}.json"
    summary = {
        "tag": tag,
        "base_url": base_url,
        "endpoint": endpoint,
        "sleep_sec": sleep_sec,
        "total_cases": len(cases),
        "ok_responses": ok_count,
        "rate_limited_responses": rate_limited_count,
        "results": results,
    }
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\n[DONE] Đã lưu kết quả tại: {out_path} "
        f"({ok_count}/{len(cases)} ok, {rate_limited_count} rate_limited 429)"
    )

    if tag.lower() == "v2":
        compare_with_v1(summary)

    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy bộ đánh giá Tuần 6 cho PC AI Assistant")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="Địa chỉ FastAPI backend")
    parser.add_argument("--cases", default=str(DEFAULT_CASES_PATH), help="Đường dẫn file test cases JSON")
    parser.add_argument("--tag", default="v2", help="Nhãn phiên bản đánh giá (ví dụ: v1, v2)")
    parser.add_argument(
        "--sleep",
        type=float,
        default=4.5,
        help="Thời gian nghỉ giữa các request (giây) để tránh vượt rate limit 15 req/phút",
    )
    args = parser.parse_args()
    run_evaluation(args.base_url, Path(args.cases), args.tag, args.sleep)


if __name__ == "__main__":
    main()