"""Compare installed CSVs with the audited versions, in Docker and Administration."""

import hashlib
import json
from pathlib import Path

RAW = Path("data/raw")


def inventory():
    records = json.loads(Path("reports/inventory.json").read_text())
    for name, data in records.items():
        try:
            with (RAW / name).open("rb") as source:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
        except FileNotFoundError:
            data["status"] = "Missing"
        else:
            data["status"] = "Match" if digest == data["sha256"] else "Changed"
    return records


if __name__ == "__main__":
    records = inventory()
    if len(records) != 4 or set(records) != {p.name for p in RAW.iterdir()}:
        raise SystemExit("Expected exactly the four audited dataset files")
    for name, data in records.items():
        if data["status"] != "Match":
            raise SystemExit(f"{name} failed SHA-256 verification")
        print(f"Verified {name}")
