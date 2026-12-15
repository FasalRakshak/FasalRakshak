import sys
import pytest
from sqlalchemy import make_url
from backend import database
from scripts.connect_supabase import pooler_url, protect_login

TEMPLATE = (
    "postgresql://postgres."
    + "a" * 20
    + ":[YOUR-PASSWORD]@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
)


def test_url_and_engine():
    url = pooler_url(TEMPLATE, "private@unsafe:/#?%")
    assert url.password == "private@unsafe:/#?%"
    assert "private" not in str(url)
    engine = database.open_engine(url)
    assert engine.driver == "psycopg"
    assert engine.get_execution_options()["schema_translate_map"] == {
        None: "fasalrakshak"
    }
    engine.dispose()
    for bad in (
        TEMPLATE.replace("5432", "6543"),
        TEMPLATE + "?sslmode=disable",
        TEMPLATE.replace("supabase.com", "supabase.com.example.org"),
    ):
        with pytest.raises(ValueError):
            pooler_url(bad, "test")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows credential protection")
def test_local_secret(tmp_path, monkeypatch):
    secret = tmp_path / "test.bin"
    monkeypatch.setattr(database, "CREDENTIAL", secret)
    monkeypatch.delenv("FASAL_DB", raising=False)
    assert database.database_url().get_backend_name() == "sqlite"
    url = pooler_url(TEMPLATE, "example-secret")
    secret.write_bytes(protect_login(url))
    assert b"example-secret" not in secret.read_bytes()
    assert database.database_url() == url
    key = database.database_identity()
    secret.write_bytes(b"invalid")
    with pytest.raises(RuntimeError):
        database.database_url()
    monkeypatch.setenv("FASAL_DB", "sqlite:///:memory:")
    assert database.database_url() == make_url("sqlite:///:memory:")
    assert database.database_identity() != key


def test_live_workspace_is_mandatory_and_isolated(monkeypatch):
    monkeypatch.setenv("FASAL_HOSTED", "1")
    monkeypatch.setenv("FASAL_DB", database.LOCAL)
    monkeypatch.delenv("FASAL_LIVE_DB", raising=False)
    with pytest.raises(RuntimeError):
        database.database_url()
    owner = pooler_url(TEMPLATE, "example-only")
    for invalid in (
        "broken",
        database.LOCAL,
        owner.render_as_string(hide_password=False),
    ):
        monkeypatch.setenv("FASAL_LIVE_DB", invalid)
        with pytest.raises(RuntimeError):
            database.database_url()
    live = owner.set(username="fasal_live_test." + owner.username.split(".")[1])
    monkeypatch.setenv("FASAL_LIVE_DB", live.render_as_string(hide_password=False))
    engine = database.open_engine(database.database_url())
    assert engine.get_execution_options()["schema_translate_map"] == {
        None: "fasalrakshak_live"
    }
    engine.dispose()
    monkeypatch.delenv("FASAL_HOSTED")
    assert database.database_url().get_backend_name() == "sqlite"
