
import os
import unittest

from etl.advanced_load import locked_connection


class TestLock(unittest.TestCase):

    def test_concurrent_lock(self):

        self.assertEqual(
            os.getenv("ETL_TEST"),
            "1"
        )

        self.assertEqual(
            os.getenv("DB_HOST"),
            "db"
        )

        # Ket noi thu nhat chiem Lock

        with locked_connection():

            # Ket noi thu hai khong duoc phep
            # lay Lock khi ket noi 1 dang giu

            with self.assertRaisesRegex(
                RuntimeError,
                "ETL_ALREADY_RUNNING"
            ):

                with locked_connection():
                    pass

        # Sau khi ket noi thu nhat giai phong Lock,
        # ket noi moi phai lay duoc Lock

        with locked_connection():
            pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
