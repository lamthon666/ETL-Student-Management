
import json
from config import ROOT, get_connection

CACHE = ROOT / ".etl_state" / "finance_cache.json"

FIELDS = "raw_id, payment_code, student_code, amount, payment_date"

HASH = "SHA2(JSON_ARRAY(payment_code, student_code, amount, payment_date), 256)"


def read_cache(path=CACHE):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))

        if obj["version"] != 1:
            return {}

        rows = obj["rows"]

        for key, value in rows.items():
            if (
                str(value["row"]["raw_id"]) != key
                or not isinstance(value["hash"], str)
                or len(value["hash"]) != 64
            ):
                return {}

        return rows

    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def plan_delta(old, hashes):
    changed = [
        k for k, h in hashes.items()
        if k not in old or old[k]["hash"] != h
    ]

    deleted = len(set(old) - set(hashes))

    return changed, deleted


def save_cache(rows, path=CACHE):
    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_suffix(".tmp")

    temp.write_text(
        json.dumps(
            {"version": 1, "rows": rows},
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temp.replace(path)


def extract_finance(mode, old):
    conn = get_connection("finance")
    cur = conn.cursor(dictionary=True)

    try:
        conn.start_transaction(
            isolation_level="REPEATABLE READ",
            consistent_snapshot=True,
            readonly=True
        )

        if mode == "full":

            cur.execute(
                f"SELECT {FIELDS}, {HASH} AS h FROM payments_raw"
            )

            fresh = {}

            for row in cur.fetchall():
                h = row.pop("h")

                fresh[str(row["raw_id"])] = {
                    "hash": h,
                    "row": row
                }

            fetched = len(fresh)
            scanned = len(fresh)
            deleted = len(set(old) - set(fresh))

        else:

            cur.execute(
                f"SELECT raw_id, {HASH} AS h FROM payments_raw"
            )

            hashes = {
                str(r["raw_id"]): r["h"]
                for r in cur.fetchall()
            }

            changed, deleted = plan_delta(old, hashes)

            changed_set = set(changed)

            fresh = {
                k: old[k]
                for k in hashes
                if k not in changed_set
            }

            for i in range(0, len(changed), 500):

                batch = changed[i:i+500]

                slots = ",".join(["%s"] * len(batch))

                cur.execute(
                    f"SELECT {FIELDS} FROM payments_raw "
                    f"WHERE raw_id IN ({slots})",
                    tuple(map(int, batch))
                )

                for row in cur.fetchall():

                    k = str(row["raw_id"])

                    fresh[k] = {
                        "hash": hashes[k],
                        "row": row
                    }

            if set(fresh) != set(hashes):
                raise RuntimeError("INCOMPLETE_FINANCE_SNAPSHOT")

            fetched = len(changed)
            scanned = len(hashes)

        conn.commit()

        rows = [
            fresh[k]["row"]
            for k in sorted(fresh, key=int)
        ]

        return rows, fresh, {
            "finance_scanned": scanned,
            "finance_fetched": fetched,
            "finance_removed_raw": deleted
        }

    finally:
        cur.close()
        conn.close()
