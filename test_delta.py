
import unittest

from datetime import date
from decimal import Decimal

from etl.delta import fingerprint, classify


COLS = [
    "payment_id",
    "student_id",
    "amount",
    "payment_date"
]


class TestDelta(unittest.TestCase):

    def setUp(self):

        self.source = {
            "payment_id": "PT0001",
            "student_id": "SV0001",
            "amount": 5000000,
            "payment_date": "2026-09-15"
        }

        self.target = {
            "payment_id": "PT0001",
            "student_id": "SV0001",
            "amount": Decimal("5000000.00"),
            "payment_date": date(2026, 9, 15)
        }

    def test_canonical_fingerprint(self):

        self.assertEqual(
            fingerprint(self.source, COLS),
            fingerprint(self.target, COLS)
        )

    def test_unchanged(self):

        rows, counts = classify(
            [self.source],
            [self.target],
            COLS,
            "incremental"
        )

        self.assertEqual(len(rows), 0)

        self.assertEqual(
            counts["unchanged"],
            1
        )

        self.assertEqual(
            counts["sent_to_load"],
            0
        )

    def test_inserted(self):

        rows, counts = classify(
            [self.source],
            [],
            COLS,
            "incremental"
        )

        self.assertEqual(len(rows), 1)

        self.assertEqual(
            counts["inserted"],
            1
        )

    def test_updated(self):

        self.source["amount"] = 5500000

        rows, counts = classify(
            [self.source],
            [self.target],
            COLS,
            "incremental"
        )

        self.assertEqual(len(rows), 1)

        self.assertEqual(
            counts["updated"],
            1
        )

    def test_full_mode(self):

        rows, counts = classify(
            [self.source],
            [self.target],
            COLS,
            "full"
        )

        self.assertEqual(len(rows), 1)

        self.assertEqual(
            counts["unchanged"],
            1
        )

    def test_missing_from_source(self):

        rows, counts = classify(
            [],
            [self.target],
            COLS,
            "incremental"
        )

        self.assertEqual(len(rows), 0)

        self.assertEqual(
            counts["missing_from_clean_source"],
            1
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
