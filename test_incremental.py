
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from etl.incremental import (
    read_cache,
    save_cache,
    plan_delta
)


class TestIncremental(unittest.TestCase):

    def test_missing_cache(self):

        with TemporaryDirectory() as folder:

            path = Path(folder) / "cache.json"

            self.assertEqual(
                read_cache(path),
                {}
            )

    def test_corrupted_cache(self):

        with TemporaryDirectory() as folder:

            path = Path(folder) / "cache.json"

            path.write_text(
                "Invalid JSON",
                encoding="utf-8"
            )

            self.assertEqual(
                read_cache(path),
                {}
            )

    def test_save_and_read_cache(self):

        with TemporaryDirectory() as folder:

            path = Path(folder) / "cache.json"

            rows = {
                "1": {
                    "hash": "a" * 64,
                    "row": {
                        "raw_id": 1,
                        "payment_code": "PT0001",
                        "student_code": "SV0001",
                        "amount": "5000000",
                        "payment_date": "15/09/2026"
                    }
                }
            }

            save_cache(rows, path)

            self.assertEqual(
                read_cache(path),
                rows
            )

    def test_plan_delta(self):

        old = {
            "1": {"hash": "a"},
            "2": {"hash": "b"},
            "3": {"hash": "c"}
        }

        hashes = {
            "1": "a",
            "2": "updated",
            "4": "new"
        }

        changed, deleted = plan_delta(
            old,
            hashes
        )

        self.assertEqual(
            set(changed),
            {"2", "4"}
        )

        self.assertEqual(deleted, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
