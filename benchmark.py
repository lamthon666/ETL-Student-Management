
import os
import argparse

import pandas as pd

from config import ROOT, get_connection
from advanced_main import run


BASE_AMOUNT = "5000000"
UPDATED_AMOUNT = "5500000"

BATCH_SIZE = 1000


# ==========================================
# KIEM TRA MOI TRUONG BENCHMARK
# ==========================================

def check_environment():

    if (
        os.getenv("ETL_BENCH") != "1"
        or os.getenv("DB_HOST") != "db"
    ):

        raise RuntimeError(
            "Benchmark must run in the isolated "
            "Docker benchmark environment."
        )

# ==========================================
# TAO DU LIEU BENCHMARK
# ==========================================

def generate_data(size):

    if size < 10:
        raise ValueError("Size must be at least 10")

    student_count = min(
        max(1, int(size * 0.4)),
        9000
    )

    payment_count = size - student_count

    students = []

    for i in range(1, student_count + 1):

        students.append({
            "student_code": f"SV{i:04d}",
            "full_name": f"Sinh vien {i:04d}",
            "birth_date": "15/05/2005",
            "class_name":
                f"cntt{(i - 1) % 10 + 1:02d}"
        })

    payments = []

    for i in range(1, payment_count + 1):

        student_id = (
            (i - 1) % student_count + 1
        )

        payments.append((
            f"PT{i:07d}",
            f"SV{student_id:04d}",
            BASE_AMOUNT,
            "15/09/2026"
        ))

    return students, payments

# ==========================================
# XOA DU LIEU DICH TRONG MOI TRUONG TEST
# ==========================================

def reset_warehouse():

    check_environment()

    conn = get_connection("data_warehouse")
    cur = conn.cursor()

    try:

        cur.execute("DELETE FROM payments")
        cur.execute("DELETE FROM students")

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        cur.close()
        conn.close()


# ==========================================
# LUU DU LIEU NGUON
# ==========================================

def seed_benchmark(size):

    check_environment()

    students, payments = generate_data(size)

    data_dir = ROOT / "data"

    data_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    pd.DataFrame(students).to_csv(
        data_dir / "students.csv",
        index=False,
        encoding="utf-8-sig"
    )

    conn = get_connection("finance")
    cur = conn.cursor()

    try:

        cur.execute(
            "DELETE FROM payments_raw"
        )

        sql = """
            INSERT INTO payments_raw
            (
                payment_code,
                student_code,
                amount,
                payment_date
            )
            VALUES (%s, %s, %s, %s)
        """

        for i in range(
            0,
            len(payments),
            BATCH_SIZE
        ):

            cur.executemany(
                sql,
                payments[i:i+BATCH_SIZE]
            )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        cur.close()
        conn.close()

    reset_warehouse()

    return len(students), len(payments)

# ==========================================
# CAP NHAT GIA TRI TAI NGUON
# ==========================================

def change_payments(count, amount):

    check_environment()

    conn = get_connection("finance")
    cur = conn.cursor()

    try:

        sql = """
            UPDATE payments_raw
            SET amount = %s
            WHERE payment_code = %s
        """

        values = [
            (amount, f"PT{i:07d}")
            for i in range(1, count + 1)
        ]

        for i in range(
            0,
            len(values),
            BATCH_SIZE
        ):

            cur.executemany(
                sql,
                values[i:i+BATCH_SIZE]
            )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        cur.close()
        conn.close()


# ==========================================
# THU THAP CHI SO
# ==========================================

def collect_metrics(
    result,
    size,
    repeat,
    changed
):

    return {
        "size": size,
        "repeat": repeat,
        "mode": result["mode"],

        "changed_payments": changed,

        "extract_ms":
            result["extract_s"] * 1000,

        "transform_ms":
            result["transform_s"] * 1000,

        "plan_ms":
            result["plan_s"] * 1000,

        "load_ms":
            result["load_s"] * 1000,

        "total_ms":
            result["total_s"] * 1000,

        "finance_scanned":
            result["finance_scanned"],

        "finance_fetched":
            result["finance_fetched"],

        "student_writes":
            result["students"]["sent_to_load"],

        "payment_writes":
            result["payments"]["sent_to_load"],

        "target_students":
            result["target_students"],

        "target_payments":
            result["target_payments"],

        "rejected":
            result["rejected"]
    }


# ==========================================
# CHAY MOT QUY MO DU LIEU
# ==========================================

def benchmark_size(size, repeats):

    student_count, payment_count = (
        seed_benchmark(size)
    )

    changed = max(
        1,
        payment_count // 100
    )

    records = []

    print(f"\n[BENCHMARK] Size: {size}")
    print(f"Students: {student_count}")
    print(f"Payments: {payment_count}")
    print(f"Changed payments: {changed}")

    for repeat in range(1, repeats + 1):

        # Dao thu tu de giam anh huong
        # cua viec mode nao chay truoc

        modes = (
            ["full", "incremental"]
            if repeat % 2 == 1
            else ["incremental", "full"]
        )

        for mode in modes:

            # Khoi phuc du lieu ban dau
            change_payments(
                changed,
                BASE_AMOUNT
            )

            # Khoi tao lai dich va cache
            # Khong tinh lan chay nay vao ket qua
            run(
                mode="full",
                compact=True
            )

            # Tao cung mot luong thay doi
            change_payments(
                changed,
                UPDATED_AMOUNT
            )

            print(
                f"[BENCHMARK] "
                f"Repeat {repeat}: {mode}"
            )

            result = run(
                mode=mode,
                compact=True
            )

            if result["status"] != "SUCCESS":

                raise RuntimeError(
                    "Benchmark run failed"
                )

            if (
                result["target_students"]
                != student_count
                or result["target_payments"]
                != payment_count
                or result["rejected"] != 0
                or result["payments"]["updated"]
                != changed
            ):

                raise RuntimeError(
                    "Benchmark data mismatch"
                )

            expected_writes = (
                payment_count
                if mode == "full"
                else changed
            )

            if (
                result["payments"]["sent_to_load"]
                != expected_writes
            ):

                raise RuntimeError(
                    "Unexpected payment write count"
                )

            records.append(
                collect_metrics(
                    result,
                    size,
                    repeat,
                    changed
                )
            )

    # Khoi phuc du lieu sau benchmark
    change_payments(
        changed,
        BASE_AMOUNT
    )

    run(
        mode="full",
        compact=True
    )

    return records

# ==========================================
# XUAT KET QUA BENCHMARK
# ==========================================

def save_benchmark(records):

    output = ROOT / "output"

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    df = pd.DataFrame(records)

    df.to_csv(
        output / "benchmark.csv",
        index=False,
        encoding="utf-8-sig"
    )

    metrics = [
        "extract_ms",
        "transform_ms",
        "plan_ms",
        "load_ms",
        "total_ms",
        "finance_scanned",
        "finance_fetched",
        "student_writes",
        "payment_writes"
    ]

    median = (
        df.groupby(["size", "mode"])[metrics]
        .median()
        .reset_index()
    )

    median.to_csv(
        output / "benchmark_median.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n[BENCHMARK] Completed")
    print(median.to_string(index=False))

    print(
        "\nOutput:",
        output / "benchmark.csv"
    )

    print(
        "Median:",
        output / "benchmark_median.csv"
    )


# ==========================================
# CHUONG TRINH CHINH
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[1000, 10000, 100000]
    )

    parser.add_argument(
        "--repeats",
        type=int,
        default=3
    )

    parser.add_argument(
        "--confirm-reset",
        action="store_true"
    )

    args = parser.parse_args()

    check_environment()

    if not args.confirm_reset:

        parser.error(
            "Use --confirm-reset to allow "
            "resetting benchmark data."
        )

    if args.repeats < 1:
        parser.error("Repeats must be positive")

    if any(size < 10 for size in args.sizes):
        parser.error("Sizes must be at least 10")

    records = []

    for size in args.sizes:

        result = benchmark_size(
            size,
            args.repeats
        )

        records.extend(result)

        save_benchmark(records)


if __name__ == "__main__":
    main()
