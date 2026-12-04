
import os
import unittest

import mysql.connector

from config import get_connection

from etl.advanced_load import (
    upsert_batches,
    S_COL,
    P_COL
)


class TestRollback(unittest.TestCase):

    def test_transaction_rollback(self):

        self.assertEqual(
            os.getenv("ETL_TEST"),
            "1"
        )

        self.assertEqual(
            os.getenv("DB_HOST"),
            "db"
        )

        conn = get_connection("data_warehouse")
        cur = conn.cursor()

        try:

            # Kiem tra du lieu ban dau

            cur.execute(
                "SELECT COUNT(*) FROM students"
            )

            before_students = cur.fetchone()[0]

            cur.execute(
                "SELECT COUNT(*) FROM payments"
            )

            before_payments = cur.fetchone()[0]

            cur.execute(
                "SELECT COUNT(*) FROM students "
                "WHERE student_id = 'SV9998'"
            )

            self.assertEqual(
                cur.fetchone()[0],
                0
            )

            conn.commit()

            # Bat dau Transaction

            conn.start_transaction()

            student = {
                "student_id": "SV9998",
                "full_name": "Rollback Test",
                "birth_date": "2005-05-15",
                "class_name": "CNTT01"
            }

            payment = {
                "payment_id": "PT_ROLLBACK",
                "student_id": "SV9998",
                "amount": -100,
                "payment_date": "2026-09-15"
            }

            try:

                # Them sinh vien hop le

                upsert_batches(
                    cur,
                    "students",
                    S_COL,
                    [student]
                )

                # Xac nhan sinh vien da duoc them
                # trong transaction chua commit

                cur.execute(
                    "SELECT COUNT(*) FROM students "
                    "WHERE student_id = 'SV9998'"
                )

                self.assertEqual(
                    cur.fetchone()[0],
                    1
                )

                # Them thanh toan khong hop le

                with self.assertRaises(
                    mysql.connector.Error
                ):

                    upsert_batches(
                        cur,
                        "payments",
                        P_COL,
                        [payment]
                    )

            finally:

                # Huy toan bo Transaction

                conn.rollback()

            # Kiem tra so luong sinh vien

            cur.execute(
                "SELECT COUNT(*) FROM students"
            )

            self.assertEqual(
                cur.fetchone()[0],
                before_students
            )

            # Kiem tra so luong thanh toan

            cur.execute(
                "SELECT COUNT(*) FROM payments"
            )

            self.assertEqual(
                cur.fetchone()[0],
                before_payments
            )

            # Sinh vien vua them khong duoc ton tai

            cur.execute(
                "SELECT COUNT(*) FROM students "
                "WHERE student_id = 'SV9998'"
            )

            self.assertEqual(
                cur.fetchone()[0],
                0
            )

        finally:

            conn.rollback()
            cur.close()
            conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
