
import os
import unittest

from advanced_main import run
from config import get_connection


class TestPipeline(unittest.TestCase):

    def setUp(self):

        if os.getenv("ETL_TEST") != "1":

            self.fail(
                "Run only in the isolated test environment"
            )

        if os.getenv("DB_HOST") != "db":

            self.fail(
                "Invalid database environment"
            )

    def read_target(self):

        conn = get_connection("data_warehouse")
        cur = conn.cursor()

        try:

            cur.execute(
                "SELECT * FROM students "
                "ORDER BY student_id"
            )

            students = cur.fetchall()

            cur.execute(
                "SELECT * FROM payments "
                "ORDER BY payment_id"
            )

            payments = cur.fetchall()

            return students, payments

        finally:

            cur.close()
            conn.close()

    def test_pipeline_idempotency(self):

        # ==================================
        # FULL ETL LAN 1
        # ==================================

        full1 = run(
            "full",
            compact=True
        )

        self.assertEqual(
            full1["status"],
            "SUCCESS"
        )

        self.assertEqual(
            full1["commit_state"],
            "YES"
        )

        self.assertEqual(
            full1["target_students"],
            40
        )

        self.assertEqual(
            full1["target_payments"],
            50
        )

        self.assertEqual(
            full1["rejected"],
            20
        )

        snapshot1 = self.read_target()

        # ==================================
        # FULL ETL LAN 2
        # ==================================

        full2 = run(
            "full",
            compact=True
        )

        self.assertEqual(
            full2["status"],
            "SUCCESS"
        )

        self.assertEqual(
            full2["commit_state"],
            "YES"
        )

        snapshot2 = self.read_target()

        self.assertEqual(
            snapshot1,
            snapshot2
        )

        for entity in ("students", "payments"):

            self.assertEqual(
                full2[entity]["inserted"],
                0
            )

            self.assertEqual(
                full2[entity]["updated"],
                0
            )

        # ==================================
        # INCREMENTAL ETL
        # ==================================

        incremental = run(
            "incremental",
            compact=True
        )

        snapshot3 = self.read_target()

        self.assertEqual(
            snapshot2,
            snapshot3
        )

        self.assertEqual(
            incremental["finance_fetched"],
            0
        )

        self.assertEqual(
            incremental["students"]["sent_to_load"],
            0
        )

        self.assertEqual(
            incremental["payments"]["sent_to_load"],
            0
        )

        self.assertEqual(
            incremental["target_students"],
            40
        )

        self.assertEqual(
            incremental["target_payments"],
            50
        )

        self.assertEqual(
            incremental["status"],
            "SUCCESS"
        )

        self.assertEqual(
            incremental["commit_state"],
            "YES"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
