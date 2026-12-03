import json
from datetime import datetime
from contextlib import contextmanager
from config import get_connection
from etl.retry import retry_read

S_COL = ["student_id", "full_name", "birth_date", "class_name"]
P_COL = ["payment_id", "student_id", "amount", "payment_date"]


@contextmanager
def locked_connection():
    conn = retry_read(lambda: get_connection("data_warehouse"))
    cur = conn.cursor()
    acquired = False
    try:
        cur.execute("SELECT GET_LOCK('student_etl_v3', 0)")
        acquired = cur.fetchone()[0] == 1
        if not acquired:
            raise RuntimeError("ETL_ALREADY_RUNNING")
        conn.commit()
        yield conn
    finally:
        try:
            if acquired and conn.is_connected():
                try:
                    conn.rollback()
                    cur.execute("SELECT RELEASE_LOCK('student_etl_v3')")
                    cur.fetchone()
                except Exception as cleanup_exc:
                    print("[LOCK CLEANUP WARNING]", cleanup_exc)
        finally:
            try:
                cur.close()
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass


def begin_run(conn, run_id, mode):
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO etl_runs (run_id,mode,started_at,status) "
                    "VALUES (%s,%s,%s,'RUNNING')", (run_id, mode, datetime.now()))
        conn.commit()
    finally:
        cur.close()


def read_target(conn):
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM students ORDER BY student_id")
        students = cur.fetchall()
        cur.execute("SELECT * FROM payments ORDER BY payment_id")
        payments = cur.fetchall()
        conn.commit()
        return students, payments
    finally:
        cur.close()


def upsert_batches(cur, table, columns, rows):
    if not rows:
        return
    names = ",".join(columns)
    slots = ",".join(["%s"] * len(columns))
    # Identifiers only come from fixed constants, not user input.
    updates = ",".join(f"{c}=new_row.{c}" for c in columns[1:])
    sql = (
        f"INSERT INTO {table} ({names}) VALUES ({slots}) AS new_row "
        f"ON DUPLICATE KEY UPDATE {updates}"
    )
    for i in range(0, len(rows), 500):
        cur.executemany(
            sql,
            [tuple(r[c] for c in columns) for r in rows[i:i + 500]],
        )


def commit_batch(conn, students, payments, rejected, summary):
    cur = conn.cursor()
    try:
        conn.start_transaction()
        upsert_batches(cur, "students", S_COL, students)
        upsert_batches(cur, "payments", P_COL, payments)
        sql = (
            "INSERT INTO etl_rejections "
            "(run_id,source,source_id,reason,raw_record) "
            "VALUES (%s,%s,%s,%s,%s)"
        )
        for i in range(0, len(rejected), 500):
            cur.executemany(
                sql,
                [
                    (
                        summary["run_id"],
                        r["source"],
                        r["source_id"],
                        r["reason"],
                        r["raw_record"],
                    )
                    for r in rejected[i:i + 500]
                ],
            )
        metrics_snapshot = {**summary, "status": "COMMITTED"}
        cur.execute(
            "UPDATE etl_runs SET status='COMMITTED', metrics=%s WHERE run_id=%s",
            (
                json.dumps(metrics_snapshot, ensure_ascii=False, default=str),
                summary["run_id"],
            ),
        )
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()

    # If commit itself fails, result may be ambiguous. No automatic write retry.
    summary["commit_state"] = "UNKNOWN"
    conn.commit()
    summary["commit_state"] = "YES"


def finish_run(conn, summary):
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE etl_runs SET status=%s, finished_at=%s, "
            "metrics=%s, error_message=%s WHERE run_id=%s",
            (
                summary["status"],
                datetime.now(),
                json.dumps(summary, ensure_ascii=False, default=str),
                summary.get("error"),
                summary["run_id"],
            ),
        )
        conn.commit()
    finally:
        cur.close()
