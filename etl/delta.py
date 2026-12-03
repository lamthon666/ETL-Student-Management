from datetime import date, datetime
from decimal import Decimal
import hashlib
import json


def normalize_for_hash(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, Decimal):
        return "0" if value == 0 else format(value.normalize(), "f")
    if isinstance(value, (int, float)):
        d = Decimal(str(value))
        return "0" if d == 0 else format(d.normalize(), "f")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def fingerprint(row, columns):
    values = [normalize_for_hash(row[c]) for c in columns]
    data = json.dumps(
        values,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def classify(rows, target, columns, mode):

    key = columns[0]

    old = {
        r[key]: fingerprint(r, columns)
        for r in target
    }

    selected = []

    counts = dict(
        inserted=0,
        updated=0,
        unchanged=0
    )

    for row in rows:

        identity = row[key]

        if identity not in old:
            kind = "inserted"

        elif old[identity] != fingerprint(row, columns):
            kind = "updated"

        else:
            kind = "unchanged"

        counts[kind] += 1

        if mode == "full" or kind != "unchanged":
            selected.append(row)

    counts["sent_to_load"] = len(selected)

    counts["missing_from_clean_source"] = len(
        set(old) - {r[key] for r in rows}
    )

    return selected, counts
