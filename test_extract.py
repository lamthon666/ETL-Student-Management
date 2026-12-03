
import unittest

from etl.extract import (
    extract_students,
    extract_payments
)


class TestExtract(unittest.TestCase):

    # Kiem tra so luong sinh vien
    def test_students_count(self):
        students = extract_students()

        self.assertEqual(len(students), 50)

    # Kiem tra so luong thanh toan
    def test_payments_count(self):
        payments = extract_payments()

        self.assertEqual(len(payments), 60)

    # Kiem tra cau truc sinh vien
    def test_students_fields(self):
        students = extract_students()

        fields = {
            "source_row",
            "student_code",
            "full_name",
            "birth_date",
            "class_name"
        }

        for row in students:
            self.assertTrue(
                fields.issubset(row.keys())
            )

    # Kiem tra cau truc thanh toan
    def test_payments_fields(self):
        payments = extract_payments()

        fields = {
            "raw_id",
            "payment_code",
            "student_code",
            "amount",
            "payment_date"
        }

        for row in payments:
            self.assertTrue(
                fields.issubset(row.keys())
            )

    # Kiem tra Extract khong sua du lieu
    def test_raw_data_preserved(self):
        students = extract_students()

        codes = [
            r["student_code"]
            for r in students
        ]

        self.assertIn("ABC", codes)
        self.assertIn("sv0002", codes)
        self.assertIn("SV-0003", codes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
