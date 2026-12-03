
import json
import pandas as pd

from datetime import datetime
from collections import Counter

from config import ROOT

from etl.extract import (
    extract_students,
    extract_payments
)

from etl.transform import (
    transform_students,
    transform_payments
)

from etl.load import (
    load_data,
    read_warehouse
)


# ==========================================
# LUU DU LIEU CSV
# ==========================================

def save_csv(rows, path, columns=None):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    pd.DataFrame(
        rows,
        columns=columns
    ).to_csv(
        path,
        index=False,
        encoding="utf-8-sig"
    )


# ==========================================
# LUU NHAT KY JSON
# ==========================================

def save_summary(summary, path):

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            summary,
            f,
            ensure_ascii=False,
            indent=4,
            default=str
        )

# ==========================================
# CHUONG TRINH ETL CHINH
# ==========================================

def main():

    # Tao ma cho moi lan chay
    run_id = datetime.now().strftime(
        "run_%Y%m%d_%H%M%S_%f"
    )

    output = ROOT / "output" / run_id

    output.mkdir(
        parents=True,
        exist_ok=False
    )

    summary = {
        "run_id": run_id,
        "started_at": datetime.now().isoformat(),
        "status": "RUNNING",
        "stage": "EXTRACT",
        "load_committed": False
    }

    print("=" * 50)
    print("STUDENT ETL PIPELINE")
    print(f"Run ID: {run_id}")
    print("=" * 50)

    try:

        # ==================================
        # BUOC 1: EXTRACT
        # ==================================

        print("\n[EXTRACT] Starting...")

        students_raw = extract_students()

        payments_raw = extract_payments()

        save_csv(
            students_raw,
            output / "extracted/students.csv"
        )

        save_csv(
            payments_raw,
            output / "extracted/payments.csv"
        )

        summary["extracted"] = {

            "students": len(students_raw),

            "payments": len(payments_raw),

            "total": (
                len(students_raw)
                + len(payments_raw)
            )
        }

        print(
            f"[EXTRACT] Students: "
            f"{len(students_raw)}"
        )

        print(
            f"[EXTRACT] Payments: "
            f"{len(payments_raw)}"
        )


        # ==================================
        # BUOC 2: TRANSFORM
        # ==================================

        summary["stage"] = "TRANSFORM"

        print("\n[TRANSFORM] Starting...")

        students, rejected_students = (
            transform_students(students_raw)
        )

        payments, rejected_payments = (
            transform_payments(
                payments_raw,
                students
            )
        )

        rejected = (
            rejected_students
            + rejected_payments
        )

        save_csv(
            students,
            output / "transformed/students.csv",
            [
                "student_id",
                "full_name",
                "birth_date",
                "class_name"
            ]
        )

        save_csv(
            payments,
            output / "transformed/payments.csv",
            [
                "payment_id",
                "student_id",
                "amount",
                "payment_date"
            ]
        )

        # Luu ban ghi bi loai
        save_csv(
            rejected,
            output / "rejected.csv",
            [
                "source",
                "source_id",
                "reason",
                "raw_record"
            ]
        )

        # Thong ke ban ghi trung
        duplicate_count = sum(
            1 for r in rejected
            if r["reason"].startswith("DUPLICATE_")
        )

        invalid_count = (
            len(rejected) - duplicate_count
        )

        summary["transformed"] = {

            "valid_students": len(students),

            "valid_payments": len(payments),

            "total_valid": (
                len(students) + len(payments)
            ),

            "rejected": len(rejected),

            "duplicates": duplicate_count,

            "invalid": invalid_count,

            "rejected_by_reason": dict(
                Counter(
                    r["reason"] for r in rejected
                )
            )
        }

        print(
            f"[TRANSFORM] Valid students: "
            f"{len(students)}"
        )

        print(
            f"[TRANSFORM] Valid payments: "
            f"{len(payments)}"
        )

        print(
            f"[TRANSFORM] Duplicates: "
            f"{duplicate_count}"
        )

        print(
            f"[TRANSFORM] Invalid: "
            f"{invalid_count}"
        )


        # ==================================
        # BUOC 3: LOAD
        # ==================================

        summary["stage"] = "LOAD"

        print("\n[LOAD] Starting...")

        load_data(students, payments)

        summary["load_committed"] = True

        summary["load_processed"] = {
            "students": len(students),
            "payments": len(payments)
        }


        # ==================================
        # DOC VA LUU DU LIEU DICH
        # ==================================

        summary["stage"] = "EXPORT_LOADED"

        loaded_students, loaded_payments = (
            read_warehouse()
        )

        save_csv(
            loaded_students,
            output / "loaded/students.csv",
            [
                "student_id",
                "full_name",
                "birth_date",
                "class_name"
            ]
        )

        save_csv(
            loaded_payments,
            output / "loaded/payments.csv",
            [
                "payment_id",
                "student_id",
                "amount",
                "payment_date"
            ]
        )

        summary["warehouse"] = {

            "students": len(loaded_students),

            "payments": len(loaded_payments),

            "total": (
                len(loaded_students)
                + len(loaded_payments)
            )
        }

        summary["stage"] = "COMPLETED"

        summary["status"] = "SUCCESS"

        print("\n[WAREHOUSE]")

        print(
            f"Students: {len(loaded_students)}"
        )

        print(
            f"Payments: {len(loaded_payments)}"
        )

        print("\n[ETL] Completed successfully")

    except Exception as exc:

        summary["status"] = "FAILED"

        summary["error"] = str(exc)

        print(f"\n[ERROR] {exc}")

        raise

    finally:

        summary["finished_at"] = (
            datetime.now().isoformat()
        )

        save_summary(
            summary,
            output / "run_summary.json"
        )

        print(f"\nOutput: {output}")

        print("=" * 50)
if __name__ == "__main__":
    main()