
import unittest

from collections import Counter

from seed import (
    make_students,
    make_payments
)

from etl.transform import (
    normalize_student_id,
    normalize_date,
    normalize_amount,
    normalize_payment_id,
    transform_students,
    transform_payments
)


class TestTransform(unittest.TestCase):

    # TEST 1: Chuan hoa ma sinh vien
    def test_student_id(self):

        self.assertEqual(
            normalize_student_id("sv0001"),
            "SV0001"
        )

        self.assertEqual(
            normalize_student_id("SV-0003"),
            "SV0003"
        )

        self.assertEqual(
            normalize_student_id("4"),
            "SV0004"
        )

    # TEST 2: Ma sinh vien sai
    def test_invalid_student_id(self):

        for value in ["ABC", "SV0000", ""]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    normalize_student_id(value)

    # TEST 3: Chuan hoa ngay thang
    def test_date(self):

        for value in [
            "15/05/2005",
            "15-05-2005",
            "2005-05-15"
        ]:

            self.assertEqual(
                normalize_date(value),
                "2005-05-15"
            )

    # TEST 4: Ngay thang sai
    def test_invalid_date(self):

        with self.assertRaises(ValueError):

            normalize_date("31/02/2026")

    # TEST 5: Chuan hoa so tien
    def test_amount(self):

        self.assertEqual(
            normalize_amount("5000000"),
            5000000
        )

    # TEST 6: So tien khong hop le
    def test_invalid_amount(self):

        for value in [
            "-1000000",
            "abc",
            "0"
        ]:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    normalize_amount(value)

    # TEST 7: Chuan hoa ma thanh toan
    def test_payment_id(self):

        self.assertEqual(
            normalize_payment_id("pt0001"),
            "PT0001"
        )

        with self.assertRaises(ValueError):

            normalize_payment_id("")

    # TEST 8: Transform sinh vien
    def test_transform_students(self):

        rows = make_students()

        clean, rejected = transform_students(rows)

        self.assertEqual(len(rows), 50)
        self.assertEqual(len(clean), 40)
        self.assertEqual(len(rejected), 10)

        ids = [
            r["student_id"]
            for r in clean
        ]

        self.assertEqual(
            len(ids),
            len(set(ids))
        )

        reasons = Counter(
            r["reason"]
            for r in rejected
        )

        self.assertEqual(
            reasons,
            {
                "DUPLICATE_STUDENT_ID": 5,
                "INVALID_STUDENT_ID": 2,
                "INVALID_NAME": 1,
                "INVALID_DATE": 1,
                "INVALID_CLASS": 1
            }
        )

    # TEST 9: Transform thanh toan
    def test_transform_payments(self):

        students, _ = transform_students(
            make_students()
        )

        clean, rejected = transform_payments(
            make_payments(),
            students
        )

        self.assertEqual(len(clean), 50)
        self.assertEqual(len(rejected), 10)

        ids = [
            r["payment_id"]
            for r in clean
        ]

        self.assertEqual(
            len(ids),
            len(set(ids))
        )

        reasons = Counter(
            r["reason"]
            for r in rejected
        )

        self.assertEqual(
            reasons,
            {
                "DUPLICATE_PAYMENT_ID": 5,
                "INVALID_AMOUNT": 2,
                "INVALID_DATE": 1,
                "STUDENT_NOT_FOUND": 1,
                "INVALID_PAYMENT_ID": 1
            }
        )

    # TEST 10: Kiem tra khoa ngoai
    def test_student_reference(self):

        students, _ = transform_students(
            make_students()
        )

        payments, _ = transform_payments(
            make_payments(),
            students
        )

        valid_ids = {
            r["student_id"]
            for r in students
        }

        for payment in payments:

            self.assertIn(
                payment["student_id"],
                valid_ids
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

