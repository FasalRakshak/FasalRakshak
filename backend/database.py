"""Select one workspace per process. Never fail over to an empty local DB."""

import hashlib
import os
from pathlib import Path

from sqlalchemy import URL, create_engine, event, make_url, text
from sqlalchemy.exc import ArgumentError

LOCAL = "sqlite:///data/farms.db"
CREDENTIAL = Path("data/supabase.bin")
SCHEMA = "fasalrakshak"
LIVE_SCHEMA = "fasalrakshak_live"


def hosted_url() -> URL:
    try:
        url = make_url(os.environ["FASAL_LIVE_DB"])
        if (
            url.get_backend_name() == "postgresql"
            and (url.username or "").startswith("fasal_live_")
            and (url.host or "").endswith(".pooler.supabase.com")
            and url.port == 5432
            and url.database == "postgres"
            and url.password
            and not url.query
        ):
            return url
    except (KeyError, ValueError, TypeError, ArgumentError):
        pass
    raise RuntimeError("A dedicated live Supabase session pooler login is required")


def database_url() -> URL:
    if os.getenv("FASAL_HOSTED") == "1":
        return hosted_url()
    if "FASAL_DB" in os.environ:
        return make_url(os.environ["FASAL_DB"])
    if not CREDENTIAL.exists():
        return make_url(LOCAL)
    try:
        import win32crypt

        _, raw = win32crypt.CryptUnprotectData(
            CREDENTIAL.read_bytes(), None, None, None, 1
        )
        return make_url(raw.decode())
    except Exception:
        raise RuntimeError(
            "Cannot unlock Supabase. Use the original Windows account or reconnect."
        ) from None


def database_identity() -> bytes:
    url = database_url()
    # The launcher compares destinations without including a password or query.
    return hashlib.sha256(
        repr((url.drivername, url.host, url.port, url.database, url.username)).encode()
    ).digest()


def open_engine(url: URL):
    if url.get_backend_name() == "sqlite":
        engine = create_engine(url)

        @event.listens_for(engine, "connect")
        def protect(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

        return engine

    if url.get_backend_name() != "postgresql":
        raise ValueError("Expected SQLite or PostgreSQL")
    args = {"connect_timeout": 10, "prepare_threshold": None}
    if url.host not in {"127.0.0.1", "::1", "localhost"}:
        if (url.host or "").endswith(".pooler.supabase.com"):
            ca = str(Path(__file__).with_name("supabase-ca.crt").resolve())
        else:
            import certifi

            ca = certifi.where()
        args.update(sslmode="verify-full", sslrootcert=ca)
    schema = LIVE_SCHEMA if (url.username or "").startswith("fasal_live_") else SCHEMA
    return create_engine(
        url.set(drivername="postgresql+psycopg"),
        connect_args=args,
        execution_options={"schema_translate_map": {None: schema}},
        pool_size=2,
        max_overflow=1,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_timeout=12,
        hide_parameters=True,
    )


def check_postgres(engine):
    schema = engine.get_execution_options()["schema_translate_map"][None]
    if schema not in (SCHEMA, LIVE_SCHEMA):
        raise RuntimeError("Unexpected workspace")
    with engine.connect() as conn:
        if schema == LIVE_SCHEMA and conn.scalar(
            text("select has_schema_privilege(current_user,'fasalrakshak','USAGE')")
        ):
            raise RuntimeError("The live role must not have desktop workspace access")
        conn.execute(
            text(
                f"select 1 from {schema}.farms, {schema}.cycles, {schema}.entries, {schema}.settings limit 0"
            )
        )
