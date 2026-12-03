
from config import get_connection


# ==========================================
# NAP DU LIEU VAO DATA WAREHOUSE
# ==========================================

def load_data(students, payments):

    conn = get_connection("data_warehouse")
    cur = conn.cursor()

    # SQL nap du lieu sinh vien
    student_sql = """
        INSERT INTO students
        (student_id, full_name,
         birth_date, class_name)
        VALUES (%s, %s, %s, %s)

        ON DUPLICATE KEY UPDATE
            full_name = %s,
            birth_date = %s,
            class_name = %s
    """

    # SQL nap du lieu thanh toan
    payment_sql = """
        INSERT INTO payments
        (payment_id, student_id,
         amount, payment_date)
        VALUES (%s, %s, %s, %s)

        ON DUPLICATE KEY UPDATE
            student_id = %s,
            amount = %s,
            payment_date = %s
    """

    try:

        conn.start_transaction()

        # NAP BANG SINH VIEN TRUOC

        for row in students:

            cur.execute(student_sql, (

                row["student_id"],
                row["full_name"],
                row["birth_date"],
                row["class_name"],

                row["full_name"],
                row["birth_date"],
                row["class_name"]
            ))

        # NAP BANG THANH TOAN SAU

        for row in payments:

            cur.execute(payment_sql, (

                row["payment_id"],
                row["student_id"],
                row["amount"],
                row["payment_date"],

                row["student_id"],
                row["amount"],
                row["payment_date"]
            ))

        # Xac nhan luu du lieu
        conn.commit()

        print(
            f"[LOAD] Processed {len(students)} students"
        )

        print(
            f"[LOAD] Processed {len(payments)} payments"
        )

    except Exception:

        # Huy giao dich neu xay ra loi
        conn.rollback()

        print("[LOAD] Transaction rolled back")

        raise

    finally:

        cur.close()

        conn.close()

# ==========================================
# DOC DU LIEU SAU KHI NAP
# ==========================================

def read_warehouse():

    conn = get_connection("data_warehouse")
    cur = conn.cursor(dictionary=True)

    try:

        # Doc bang sinh vien
        cur.execute("""
            SELECT
                student_id,
                full_name,
                birth_date,
                class_name
            FROM students
            ORDER BY student_id
        """)

        students = cur.fetchall()

        # Doc bang thanh toan
        cur.execute("""
            SELECT
                payment_id,
                student_id,
                amount,
                payment_date
            FROM payments
            ORDER BY payment_id
        """)

        payments = cur.fetchall()

        return students, payments

    finally:

        cur.close()

        conn.close()
