
import time

TRANSIENT = {
    2002, 2003, 2006, 2013,
    2055, 1205, 1213
}


def retry_read(fn, attempts=3, sleep=time.sleep):

    if attempts < 1:
        raise ValueError("attempts must be positive")

    for i in range(attempts):

        try:
            return fn()

        except Exception as exc:

            if (
                getattr(exc, "errno", None)
                not in TRANSIENT
                or i == attempts - 1
            ):
                raise

            delay = 2 ** i

            print(
                f"[RETRY] attempt {i+1} failed;"
                f" wait {delay}s"
            )

            sleep(delay)
