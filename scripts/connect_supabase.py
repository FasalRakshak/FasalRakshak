"""Provision a new FasalRakshak workspace. Keep the owner password in memory only."""

import getpass
import os
import re
import secrets
import sys
from pathlib import Path

from psycopg import sql
from sqlalchemy import URL, text

from backend.database import CREDENTIAL, check_postgres, database_url, open_engine

MIGRATION = Path("supabase/migrations/20261215101855_private_farm_workspace.sql")


def pooler_url(template: str, password: str) -> URL:
    # Only accept Supabase session endpoints, never arbitrary hosts or URI options.
    match = re.fullmatch(
        r"postgres(?:ql)?://postgres\.([a-z0-9]{20}):[^@/]*@"
        r"([a-z0-9-]+\.pooler\.supabase\.com):5432/postgres/?",
        template.strip(),
    )
    if not match or not password:
        raise ValueError(
            "Use Connect > Session pooler > URI (port 5432), with the password placeholder."
        )
    ref, host = match.groups()
    return URL.create(
        "postgresql+psycopg",
        username="postgres." + ref,
        password=password,
        host=host,
        port=5432,
        database="postgres",
    )


def provision(owner: URL) -> URL:
    # A different login per installation allows individual revocation.
    name = "fasal_" + secrets.token_hex(8)
    secret = secrets.token_urlsafe(32)
    engine = open_engine(owner)
    try:
        with engine.begin() as conn:
            conn.execute(text("select pg_advisory_xact_lock(673288431)"))
            if conn.scalar(text("select to_regnamespace('fasalrakshak')")) is None:
                conn.exec_driver_sql(MIGRATION.read_text(encoding="utf-8"))
            else:
                count = conn.scalar(
                    text("""
                    select count(*) from pg_class
                    where relnamespace = 'fasalrakshak'::regnamespace
                    and relname in ('farms','cycles','entries','settings') and relrowsecurity
                """)
                )
                if count != 4:
                    raise ValueError(
                        "Existing schema differs from FasalRakshak. Setup stopped."
                    )
            # Send a salted SCRAM verifier rather than a plaintext password in SQL.
            raw = conn.connection.driver_connection
            verifier = raw.pgconn.encrypt_password(
                secret.encode(), name.encode(), b"scram-sha-256"
            )
            raw.execute(
                sql.SQL(
                    "create role {} login password {} in role fasal_workspace"
                ).format(sql.Identifier(name), sql.Literal(verifier.decode()))
            )
    finally:
        engine.dispose()
    return owner.set(username=name + owner.username[len("postgres") :], password=secret)


def protect_login(url: URL) -> bytes:
    import win32crypt

    return win32crypt.CryptProtectData(
        url.render_as_string(hide_password=False).encode(),
        "FasalRakshak",
        None,
        None,
        None,
        1,
    )


def verify(url: URL):
    app_db = open_engine(url)
    try:
        check_postgres(app_db)
        with app_db.connect() as conn:
            if conn.scalar(text("select current_user")) != url.username.split(".")[0]:
                raise ValueError("Unexpected application role.")
            if conn.scalar(
                text("select has_schema_privilege('fasalrakshak','create')")
            ):
                raise ValueError("The app login must not own the workspace.")
            # Exercise a write without saving a test record or consuming a farm ID.
            key = "connection_test:" + secrets.token_hex(12)
            conn.execute(
                text(
                    "insert into fasalrakshak.settings (key, value) values (:k, '{}')"
                ),
                {"k": key},
            )
            conn.rollback()
    finally:
        app_db.dispose()


def request_owner():
    endpoint = Path("data/supabase.uri")
    if endpoint.exists():
        # A dashboard URI template contains a placeholder, never a password.
        from tkinter import Tk, simpledialog

        template = endpoint.read_text().strip()
        target = pooler_url(template, "check")
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            password = simpledialog.askstring(
                "FasalRakshak | Connect to Supabase",
                f"Project: {target.username.split('.')[1]}\nHost: {target.host}\n\n"
                "Enter the database password you set in Supabase.\n"
                "It will not be saved. Your SQLite records stay local.",
                show="*",
                parent=root,
            )
        finally:
            root.destroy()
        if not password:
            raise EOFError
        return target.set(password=password)
    if not sys.stdin.isatty():
        raise ValueError("Run CONNECT_SUPABASE.bat in a private Windows console.")
    print(
        "Copy the URI from Supabase > Connect > Session pooler without editing the placeholder."
    )
    template = getpass.getpass("Paste URI here (hidden), then press Enter: ")
    pooler_url(template, "check")
    return pooler_url(template, getpass.getpass("Database password (hidden): "))


def main():
    if "FASAL_DB" in os.environ:
        raise ValueError(
            "An explicit FASAL_DB override is active. Clear it before connecting."
        )
    if CREDENTIAL.exists():
        verify(database_url())
        print("This Windows account already has a verified PostgreSQL connection.")
        return
    print(
        "Existing SQLite records stay local. This creates or joins a shared farm workspace."
    )
    CREDENTIAL.parent.mkdir(exist_ok=True)
    pending = CREDENTIAL.with_suffix(".pending")
    if not pending.exists():
        app_url = provision(request_owner())
        with pending.open("xb") as out:
            out.write(protect_login(app_url))
    else:
        import win32crypt
        from sqlalchemy import make_url

        raw = win32crypt.CryptUnprotectData(pending.read_bytes(), None, None, None, 1)[
            1
        ]
        app_url = make_url(raw.decode())
    verify(app_url)
    pending.rename(CREDENTIAL)
    print("Verified the restricted PostgreSQL login and all four tables.")
    print("The owner password was not saved. Start the new workspace with start.bat.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("Connection setup cancelled.")
    except ValueError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        # Never echo a connection URL, password, verifier or driver parameters.
        state = getattr(getattr(exc, "orig", exc), "sqlstate", None)
        sys.exit(
            f"Connection failed ({type(exc).__name__}, SQL state {state or 'unavailable'}). "
            "Check internet, project status, Session pooler URI and password. "
            "Retry after provisioning finishes. See docs/SUPABASE.md."
        )
