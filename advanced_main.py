import argparse
import json
from collections import Counter
from time import perf_counter
from uuid import uuid4
from datetime import datetime
import pandas as pd
from config import ROOT
from etl.extract import extract_students
from etl.transform import transform_students, transform_payments
from etl.retry import retry_read
from etl.incremental import read_cache, save_cache, extract_finance
from etl.delta import classify
from etl.advanced_load import (locked_connection, begin_run, read_target,
    commit_batch, finish_run, S_COL, P_COL)

S_RAW = ["source_row", "student_code", "full_name", "birth_date", "class_name"]
P_RAW = ["raw_id", "payment_code", "student_code", "amount", "payment_date"]
R_COL = ["source", "source_id", "reason", "raw_record"]


def save_csv(out, name, rows, columns):
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False,
                                               encoding="utf-8-sig")


def run(mode, compact=False):
    if mode not in ("full", "incremental"):
        raise ValueError("INVALID_MODE")
    run_id = uuid4().hex
    out = ROOT / "output" / ("v3_" + run_id)
    out.mkdir(parents=True)
    total_start = perf_counter()
    s = dict(run_id=run_id, mode=mode, compact=compact,
             started_at=datetime.now().isoformat(), status="FAILED",
             stage="LOCK", commit_state="NO")
    try:
        with locked_connection() as conn:
            begin_run(conn, run_id, mode)
            try:
                s["stage"] = "EXTRACT"
                t = perf_counter()
                sr = extract_students()
                old = read_cache()
                pr, fresh, stats = retry_read(lambda: extract_finance(mode, old))
                s.update(stats, source_students=len(sr), source_payments=len(pr))
                s["extract_s"] = perf_counter() - t
                if not compact:
                    save_csv(out, "extracted/students.csv", sr, S_RAW)
                    save_csv(out, "extracted/payments.csv", pr, P_RAW)

                s["stage"] = "TRANSFORM"
                t = perf_counter()
                students, se = transform_students(sr)
                payments, pe = transform_payments(pr, students)
                rejected = se + pe
                s.update(clean_students=len(students), clean_payments=len(payments),
                         rejected=len(rejected), reasons=dict(Counter(
                             r["reason"] for r in rejected)))
                s["transform_s"] = perf_counter() - t
                if not compact:
                    save_csv(out, "transformed/students.csv", students, S_COL)
                    save_csv(out, "transformed/payments.csv", payments, P_COL)
                save_csv(out, "rejected.csv", rejected, R_COL)

                s["stage"] = "PLAN"
                t = perf_counter()
                ds, dp = read_target(conn)
                sw, sc = classify(students, ds, S_COL, mode)
                pw, pc = classify(payments, dp, P_COL, mode)
                s.update(students=sc, payments=pc, plan_s=perf_counter()-t)
                if not compact:
                    save_csv(out, "delta/students.csv", sw, S_COL)
                    save_csv(out, "delta/payments.csv", pw, P_COL)

                s["stage"] = "LOAD"
                t = perf_counter()
                commit_batch(conn, sw, pw, rejected, s)
                s["load_s"] = perf_counter() - t

                s["stage"] = "EXPORT"
                ds, dp = read_target(conn)
                s.update(target_students=len(ds), target_payments=len(dp))
                if not compact:
                    save_csv(out, "loaded/students.csv", ds, S_COL)
                    save_csv(out, "loaded/payments.csv", dp, P_COL)
                save_cache(fresh)
                s.update(stage="DONE", status="SUCCESS")
                s["total_s"] = perf_counter() - total_start
                finish_run(conn, s)
            except Exception as exc:
                s["error"] = str(exc)
                if s["commit_state"] == "YES":
                    s["status"] = "EXPORT_FAILED"
                elif s["commit_state"] == "UNKNOWN":
                    s["status"] = "COMMIT_UNKNOWN"
                # Do not overwrite COMMITTED if the commit outcome is unknown.
                if s["commit_state"] != "UNKNOWN":
                    try:
                        conn.rollback()
                        finish_run(conn, s)
                    except Exception as log_error:
                        print("[HISTORY ERROR]", log_error)
                raise
    except Exception as exc:
        s["error"] = str(exc)
        if s["status"] == "SUCCESS":
            s["status"] = "EXPORT_FAILED"
        print("[FAILED]", s["stage"], exc)
        raise
    finally:
        s["finished_at"] = datetime.now().isoformat()
        s.setdefault("total_s", perf_counter() - total_start)
        (out / "run_summary.json").write_text(json.dumps(s, indent=2,
            ensure_ascii=False), encoding="utf-8")
        print(json.dumps(s, indent=2, ensure_ascii=False))
        print("Output:", out)
    return s


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["full", "incremental"], default="full")
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    run(args.mode, args.compact)
