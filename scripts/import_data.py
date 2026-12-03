import csv
from pathlib import Path
import psycopg2

DB_CONFIG = {
    "host": "localhost",
    "port": 6666,
    "dbname": "pc_ai_assistant",
    "user": "postgres",
    "password": "Vipboy95@1",
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

CSV_TO_TABLE = {
    "cpus.csv": "cpus",
    "motherboards.csv": "motherboards",
    "rams.csv": "rams",
    "gpus.csv": "gpus",
    "ssds.csv": "ssds",
    "psus.csv": "psus",
    "cases.csv": "cases",
    "coolers.csv": "coolers",
    "compatibility_rules.csv": "compatibility_rules",
    "cooling_assembly_guides.csv": "cooling_assembly_guides",
    "troubleshooting_guides.csv": "troubleshooting_guides",
}


def import_all():
    conn = psycopg2.connect(**DB_CONFIG)
    error_count = 0
    try:
        for csv_name, table_name in CSV_TO_TABLE.items():
            csv_path = DATA_DIR / csv_name
            if not csv_path.exists():
                print(f"[SKIP] Không tìm thấy {csv_path}")
                continue

            with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                if not headers:
                    print(f"[SKIP] {csv_name} rỗng")
                    continue

                headers = [h.strip() for h in headers]
                expected_cols = len(headers)
                rows = [row for row in reader if any(cell.strip() for cell in row)]
                if not rows:
                    print(f"[SKIP] {csv_name} chưa có dòng dữ liệu (mới có header)")
                    continue

            placeholders = ", ".join(["%s"] * expected_cols)
            columns = ", ".join(headers)
            insert_sql = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"

            inserted_in_table = 0
            try:
                with conn.cursor() as cur:
                    cur.execute(f"TRUNCATE TABLE {table_name} CASCADE;")
                    for line_no, row in enumerate(rows, start=2):
                        if len(row) != expected_cols:
                            error_count += 1
                            print(
                                f"[ERR-COL] {csv_name} dòng {line_no}: có {len(row)} cột, "
                                f"cần {expected_cols} cột -> {row}"
                            )
                            continue

                        cleaned_row = [
                            None if val.strip() == "" else val.strip() for val in row
                        ]
                        try:
                            cur.execute("SAVEPOINT sp_row;")
                            cur.execute(insert_sql, cleaned_row)
                            cur.execute("RELEASE SAVEPOINT sp_row;")
                            inserted_in_table += 1
                        except Exception as row_err:
                            cur.execute("ROLLBACK TO SAVEPOINT sp_row;")
                            error_count += 1
                            print(
                                f"[ERR-DB] {csv_name} -> {table_name} dòng {line_no}: "
                                f"{row_err.pgerror or row_err} | dữ liệu: {cleaned_row}"
                            )

                conn.commit()
                print(f"[OK] {csv_name} -> {table_name}: nạp {inserted_in_table}/{len(rows)} dòng")
            except Exception as tbl_err:
                conn.rollback()
                error_count += 1
                print(f"[ERROR] Bảng {table_name} ({csv_name}): {tbl_err}")

        print(f"Hoàn tất quá trình nạp! Tổng số dòng/mục gặp lỗi: {error_count}")
    finally:
        conn.close()


if __name__ == "__main__":
    import_all()