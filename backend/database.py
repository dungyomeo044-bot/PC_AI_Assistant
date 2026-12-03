import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import psycopg2
from psycopg2.extras import RealDictCursor
from backend.config import DB_CONFIG

ALLOWED_TABLES = {
    "cpus", "motherboards", "rams", "gpus",
    "ssds", "psus", "cases", "coolers",
    "compatibility_rules", "cooling_assembly_guides", "troubleshooting_guides"
}

ID_COLUMN_MAP = {
    "cpus": "cpu_id",
    "motherboards": "mb_id",
    "rams": "ram_id",
    "gpus": "gpu_id",
    "ssds": "ssd_id",
    "psus": "psu_id",
    "cases": "case_id",
    "coolers": "cooler_id",
}


def get_connection():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)


def check_db_health() -> dict:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database() AS db, COUNT(*) AS cpu_count FROM cpus;")
            row = cur.fetchone()
            return {"status": "connected", "database": row["db"], "sample_cpu_rows": row["cpu_count"]}
    finally:
        conn.close()


def fetch_table_rows(table_name: str, limit: int = 50) -> list:
    if table_name not in ALLOWED_TABLES:
        raise ValueError(f"Bảng '{table_name}' không hợp lệ.")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {table_name} LIMIT %s;", (limit,))
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_component_by_id_or_name(table_name: str, identifier: str) -> dict | None:
    if table_name not in ID_COLUMN_MAP:
        raise ValueError(f"Không hỗ trợ tra cứu linh kiện ở bảng '{table_name}'.")
    id_col = ID_COLUMN_MAP[table_name]
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT * FROM {table_name}
                WHERE UPPER({id_col}) = UPPER(%s)
                   OR name ILIKE %s
                LIMIT 1;
                """,
                (identifier.strip(), f"%{identifier.strip()}%"),
            )
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def get_troubleshooting_by_code(symptom_code: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM troubleshooting_guides WHERE UPPER(symptom_code) = UPPER(%s) LIMIT 1;",
                (symptom_code.strip(),),
            )
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()