
import pandas as pd
from config import ROOT, get_connection


# ==========================================
# TRICH XUAT DU LIEU TU CSV
# ==========================================

def extract_students():

    df = pd.read_csv(
        ROOT / "data/students.csv",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    required = {
        "student_code",
        "full_name",
        "birth_date",
        "class_name"
    }

    # Kiem tra cau truc CSV
    if not required.issubset(df.columns):
        raise ValueError("CSV_MISSING_COLUMNS")

    # Them so dong de truy vet loi
    df.insert(
        0,
        "source_row",
        range(2, len(df) + 2)
    )

    return df.to_dict("records")


# ==========================================
# TRICH XUAT DU LIEU TU MYSQL
# ==========================================

def extract_payments():

    conn = get_connection("finance")

    cur = conn.cursor(dictionary=True)

    try:

        cur.execute("""
            SELECT
                raw_id,
                payment_code,
                student_code,
                amount,
                payment_date
            FROM payments_raw
            ORDER BY raw_id
        """)

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
