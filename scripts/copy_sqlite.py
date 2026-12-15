"""One-time, read-only SQLite snapshot into an empty FasalRakshak PostgreSQL workspace."""

import argparse
import json
import sqlite3
from pathlib import Path

from sqlalchemy import select, text

from backend.main import Farm, Cycle, Entry, Setting, engine


def snapshot(path):
    src = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    try:
        src.execute("begin")
        if src.execute("pragma foreign_key_check").fetchone():
            raise ValueError("Local foreign key check failed.")
        data = {}
        for table, key, payload in (
            ("farms", "id", "profile"),
            ("cycles", "id", "plan"),
            ("entries", "id", "data"),
            ("settings", "key", "value"),
        ):
            rows = [
                dict(row)
                for row in src.execute(f"select * from {table} order by {key}")
            ]
            for row in rows:
                row[payload] = json.loads(row[payload])
            data[table] = rows
        return data
    finally:
        src.close()


def copy_workspace(db, data):
    if db.name != "postgresql":
        raise ValueError("Connect PostgreSQL before importing.")
    tables = [model.__table__ for model in (Farm, Cycle, Entry, Setting)]
    with db.begin() as conn:
        conn.execute(text("select pg_advisory_xact_lock(673288431)"))
        for table in tables:
            if conn.execute(select(table).limit(1)).first():
                raise ValueError("Destination must be empty. No records were copied.")
        ids = {t.name: {} for t in tables}
        expected = {t.name: [] for t in tables}

        def add(model, record):
            table = model.__table__
            row = dict(record)
            old = row.pop("id", None)
            if old is not None:
                new = conn.scalar(table.insert().values(**row).returning(table.c.id))
                ids[table.name][old] = new
                row["id"] = new
            else:
                conn.execute(table.insert().values(**row))
            expected[table.name].append(row)

        def entry(row):
            cid = row["cycle"]
            add(
                Entry,
                dict(
                    row,
                    farm=ids["farms"][row["farm"]],
                    cycle=ids["cycles"][cid] if cid is not None else None,
                ),
            )

        for row in data["farms"]:
            add(Farm, row)
        # Rankings precede cycle creation. Preserve both histories in insertion order.
        entries = iter(data["entries"])
        for row in data["cycles"]:
            rank = row["plan"]["ranking"]
            while rank not in ids["entries"]:
                source = next(entries, None)
                if source is None:
                    raise ValueError("Missing crop ranking. Import rolled back.")
                entry(source)
            plan = dict(row["plan"], ranking=ids["entries"][rank])
            add(Cycle, dict(row, farm=ids["farms"][row["farm"]], plan=plan))
        for row in entries:
            entry(row)
        for row in data["settings"]:
            add(Setting, row)
        for table in tables:
            key = next(iter(table.primary_key.columns))
            rows = conn.execute(select(table).order_by(key)).mappings().all()
            if rows != expected[table.name]:
                raise ValueError(
                    f"Verification failed for {table.name}. Import rolled back."
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy all records, including personal details.",
    )
    args = parser.parse_args()
    data = snapshot(Path("data/farms.db"))
    print({k: len(v) for k, v in data.items()})
    if args.copy:
        copy_workspace(engine, data)
        print("All records verified and committed. SQLite remains unchanged.")
    else:
        print("Preview only. Use --copy to import into an empty PostgreSQL database.")
