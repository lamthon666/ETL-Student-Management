
import unittest
from unittest.mock import Mock

from etl.retry import retry_read


class TemporaryError(Exception):
    errno = 2006


class PermanentError(Exception):
    errno = 1064


class TestRetry(unittest.TestCase):

    def test_retry_success(self):

        fn = Mock(
            side_effect=[
                TemporaryError("Connection lost"),
                "SUCCESS"
            ]
        )

        sleep = Mock()

        result = retry_read(fn, sleep=sleep)

        self.assertEqual(result, "SUCCESS")
        self.assertEqual(fn.call_count, 2)

        sleep.assert_called_once_with(1)

    def test_permanent_error(self):

        fn = Mock(
            side_effect=PermanentError("SQL error")
        )

        sleep = Mock()

        with self.assertRaises(PermanentError):
            retry_read(fn, sleep=sleep)

        self.assertEqual(fn.call_count, 1)

        sleep.assert_not_called()

    def test_max_attempts(self):

        fn = Mock(
            side_effect=TemporaryError(
                "Connection lost"
            )
        )

        sleep = Mock()

        with self.assertRaises(TemporaryError):

            retry_read(
                fn,
                attempts=3,
                sleep=sleep
            )

        self.assertEqual(fn.call_count, 3)

        self.assertEqual(
            [c.args[0] for c in sleep.call_args_list],
            [1, 2]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
