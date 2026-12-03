
def code_for(i):
    forms = [
        f"SV{i:04d}",
        f"sv{i:04d}",
        f"SV-{i:04d}",
        str(i)
    ]

    return forms[(i - 1) % 4]


# ==========================================
# TAO DU LIEU SINH VIEN
# ==========================================

def make_students():
    dates = [
        "15/05/2005",
        "2005-05-15",
        "15-05-2005"
    ]

    rows = []

    # Tao 40 ban ghi hop le
    for i in range(1, 41):
        rows.append(dict(
            student_code=code_for(i),
            full_name=f"Sinh vien {i:02d}",
            birth_date=dates[(i - 1) % 3],
            class_name=f"cntt{(i - 1) % 3 + 1:02d}"
        ))

    # Tao 5 ban ghi trung lap
    for i in range(1, 6):
        row = dict(rows[i - 1])
        row["student_code"] = f"sv-{i:04d}"
        rows.append(row)

    # Tao 5 ban ghi khong hop le
    bad = [
        ("ABC", "Sinh vien loi", "15/05/2005", "CNTT01"),
        ("SV0041", "", "15/05/2005", "CNTT01"),
        ("SV0042", "Sinh vien loi", "31/02/2005", "CNTT01"),
        ("SV0043", "Sinh vien loi", "15/05/2005", ""),
        ("SV0000", "Sinh vien loi", "15/05/2005", "CNTT01"),
    ]

    fields = [
        "student_code",
        "full_name",
        "birth_date",
        "class_name"
    ]

    rows.extend(dict(zip(fields, r)) for r in bad)

    return rows


# ==========================================
# TAO DU LIEU THANH TOAN
# ==========================================

def make_payments():
    dates = [
        "15/09/2026",
        "2026-09-15",
        "15-09-2026"
    ]

    rows = []

    # Tao 50 giao dich hop le
    for i in range(1, 51):
        student = (i - 1) % 40 + 1

        rows.append(dict(
            payment_code=f"PT{i:04d}",
            student_code=code_for(student),
            amount="5000000",
            payment_date=dates[(i - 1) % 3]
        ))

    # Tao 5 giao dich trung lap
    for i in range(1, 6):
        row = dict(rows[i - 1])
        row["payment_code"] = f"pt{i:04d}"
        rows.append(row)

    # Tao 5 giao dich khong hop le
    bad = [
        ("PT0051", "SV0001", "-1000000", "15/09/2026"),
        ("PT0052", "SV0002", "abc", "15/09/2026"),
        ("PT0053", "SV0003", "5000000", "31/02/2026"),
        ("PT0054", "SV9999", "5000000", "15/09/2026"),
        ("", "SV0004", "5000000", "15/09/2026"),
    ]

    fields = [
        "payment_code",
        "student_code",
        "amount",
        "payment_date"
    ]

    rows.extend(dict(zip(fields, r)) for r in bad)

    return rows


# ==========================================
# LUU DU LIEU VAO CSV VA MYSQL
# ==========================================

def main():
    import pandas as pd
    from config import ROOT, get_connection

    students = make_students()
    payments = make_payments()

    # Tao file CSV sinh vien
    (ROOT / "data").mkdir(exist_ok=True)

    pd.DataFrame(students).to_csv(
        ROOT / "data/students.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Ket noi MySQL
    conn = get_connection("finance")
    cur = conn.cursor()

    try:
        # Xoa du lieu cu trong bang demo
        cur.execute("DELETE FROM payments_raw")

        sql = """
            INSERT INTO payments_raw
            (payment_code, student_code,
             amount, payment_date)
            VALUES (%s, %s, %s, %s)
        """

        cur.executemany(sql, [
            (
                r["payment_code"],
                r["student_code"],
                r["amount"],
                r["payment_date"]
            )
            for r in payments
        ])

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    print(
        f"Seed: {len(students)} students, "
        f"{len(payments)} payments"
    )


if __name__ == "__main__":
    main()
