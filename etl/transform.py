
import re
import json
from datetime import datetime


# ==========================================
# CHUAN HOA CHUOI
# ==========================================

def text(value):
    return "" if value is None else str(value).strip()


# ==========================================
# CHUAN HOA MA SINH VIEN
# ==========================================

def normalize_student_id(value):

    m = re.fullmatch(
        r"(?:SV[- ]?)?([0-9]{1,4})",
        text(value).upper()
    )

    if not m or int(m.group(1)) == 0:
        raise ValueError("INVALID_STUDENT_ID")

    return f"SV{int(m.group(1)):04d}"


# ==========================================
# CHUAN HOA NGAY THANG
# ==========================================

def normalize_date(value):

    formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d"
    ]

    for fmt in formats:

        try:
            d = datetime.strptime(
                text(value), fmt
            ).date()

            if d.year < 1000:
                raise ValueError()

            return d.isoformat()

        except ValueError:
            pass

    raise ValueError("INVALID_DATE")


# ==========================================
# CHUAN HOA SO TIEN
# ==========================================

def normalize_amount(value):

    raw = text(value)

    if not re.fullmatch(r"[0-9]{1,12}", raw):
        raise ValueError("INVALID_AMOUNT")

    amount = int(raw)

    if amount <= 0:
        raise ValueError("INVALID_AMOUNT")

    return amount


# ==========================================
# KIEM TRA TRUONG BAT BUOC
# ==========================================

def required(value, limit, error):

    result = " ".join(text(value).split())

    if not result or len(result) > limit:
        raise ValueError(error)

    return result


# ==========================================
# CHUAN HOA MA THANH TOAN
# ==========================================

def normalize_payment_id(value):

    result = text(value).upper()

    if not re.fullmatch(
        r"[A-Z0-9_-]{1,30}",
        result
    ):
        raise ValueError("INVALID_PAYMENT_ID")

    return result
def reject(source, source_id, reason, row):

    return dict(
        source=source,
        source_id=source_id,
        reason=str(reason),
        raw_record=json.dumps(
            row,
            ensure_ascii=False,
            default=str
        )
    )

# ==========================================
# TRANSFORM DU LIEU SINH VIEN
# ==========================================

def transform_students(rows):

    clean = []
    rejected = []
    seen = set()

    for row in rows:

        try:

            # Chuan hoa du lieu
            item = dict(

                student_id=normalize_student_id(
                    row["student_code"]
                ),

                full_name=required(
                    row["full_name"],
                    100,
                    "INVALID_NAME"
                ),

                birth_date=normalize_date(
                    row["birth_date"]
                ),

                class_name=required(
                    text(row["class_name"]).upper(),
                    30,
                    "INVALID_CLASS"
                )
            )

            # Kiem tra trung ma sinh vien
            key = item["student_id"]

            if key in seen:
                raise ValueError(
                    "DUPLICATE_STUDENT_ID"
                )

            # Luu ma sinh vien da xu ly
            seen.add(key)

            # Them ban ghi hop le
            clean.append(item)

        except ValueError as exc:

            # Ghi nhan ban ghi bi loai
            rejected.append(
                reject(
                    "students.csv",
                    row.get("source_row"),
                    exc,
                    row
                )
            )

    return clean, rejected

# ==========================================
# TRANSFORM DU LIEU THANH TOAN
# ==========================================

def transform_payments(rows, students, existing_student_ids=None):
    clean = []
    rejected = []
    seen = set()

    valid_ids = {r["student_id"] for r in students}
    if existing_student_ids:
        valid_ids.update(existing_student_ids)

    for row in rows:

        try:

            # Chuan hoa du lieu thanh toan
            item = dict(

                payment_id=normalize_payment_id(
                    row["payment_code"]
                ),

                student_id=normalize_student_id(
                    row["student_code"]
                ),

                amount=normalize_amount(
                    row["amount"]
                ),

                payment_date=normalize_date(
                    row["payment_date"]
                )
            )

            # Kiem tra sinh vien ton tai
            if item["student_id"] not in valid_ids:

                raise ValueError(
                    "STUDENT_NOT_FOUND"
                )

            # Kiem tra trung ma thanh toan
            key = item["payment_id"]

            if key in seen:

                raise ValueError(
                    "DUPLICATE_PAYMENT_ID"
                )

            # Luu ma thanh toan da xu ly
            seen.add(key)

            # Them giao dich hop le
            clean.append(item)

        except ValueError as exc:

            # Ghi nhan giao dich bi loai
            rejected.append(
                reject(
                    "finance.payments_raw",
                    row.get("raw_id"),
                    exc,
                    row
                )
            )

    return clean, rejected
