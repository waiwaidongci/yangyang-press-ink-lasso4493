"""Late density corrections overlay the frozen observation batch in registration order."""
import hashlib
import json


def apply(rows, corrections):
    """Return rows with registered corrections merged, keeping the original row order.

    Only density values change, so the resampling groups derived from row order stay
    identical to the version the ink table received (沿用原抽样分组).
    """
    latest = {}
    for correction in corrections:  # corrections arrive in registration (seq) order
        latest[correction["observation_id"]] = correction["density"]
    return [
        {**row, "density": latest[row["id"]]} if row["id"] in latest else dict(row)
        for row in rows
    ]


def checksum(rows):
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode(),
    ).hexdigest()
