"""Run on a disposable local pgserver cluster. Never touches live users or farm data."""

import os
import secrets
import tempfile
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

import pgserver
from backend.database import open_engine


def exercise(uri):
    admin = open_engine(make_url(uri))
    project = "x" * 20
    user = "fasal_live_test." + project
    password = secrets.token_hex(20)
    actors = {name: str(uuid4()) for name in ("first", "second")}
    with admin.begin() as db:
        db.exec_driver_sql(
            "create schema auth; create table auth.users (id uuid primary key); create schema fasalrakshak;"
        )
        for uid in actors.values():
            db.execute(text("insert into auth.users values (:id)"), {"id": uid})
        for migration in (
            "20261215160000_live_farm_workspace",
            "20261216090000_live_farm_ownership",
        ):
            db.exec_driver_sql(Path(f"supabase/migrations/{migration}.sql").read_text())
        db.exec_driver_sql(
            f"""create role "{user}" login password '{password}' in role fasal_live_workspace"""
        )
    os.environ["FASAL_DB"] = (
        make_url(uri)
        .set(username=user, password=password)
        .render_as_string(hide_password=False)
    )
    os.environ["FASAL_ADMIN"] = "test-admin"
    os.environ["SUPABASE_PUBLISHABLE_KEY"] = "sb_publishable_test"
    os.environ["DEMO_PASSWORD"] = secrets.token_hex(18)
    from backend.main import app, accounts, engine

    def auth(request):
        assert request.url.path == "/auth/v1/user"
        token = request.headers["authorization"].split(" ")[1]
        if token not in actors:
            return httpx.Response(401)
        return httpx.Response(
            200,
            json={
                "id": actors[token],
                "role": "authenticated",
                "email": token + "@example.org",
            },
        )

    accounts.client = httpx.Client(transport=httpx.MockTransport(auth))
    api = TestClient(app)
    assert api.get("/api/access").json()["hosted"]
    assert api.get("/api/farms").status_code == 401
    assert (
        api.get("/api/farms", headers={"authorization": "Bearer invalid"}).status_code
        == 401
    )
    assert api.post("/api/demo/login", json={"password": "bad"}).status_code == 401
    token = api.post(
        "/api/demo/login", json={"password": os.environ["DEMO_PASSWORD"]}
    ).json()["token"]
    demo = {"Authorization": "Demo " + token}
    a = {"Authorization": "Bearer first"}
    b = {"Authorization": "Bearer second"}
    profile = dict(
        name="Test farm",
        farmer="Tester",
        state="Maharashtra",
        district="Pune",
        area=2,
        unit="ha",
        soil="Loam",
        season="Kharif",
        irrigation="Available",
        N=90,
        P=42,
        K=43,
        ph=6.5,
    )
    climate = dict(temperature=21, humidity=82, rainfall=203)
    ids = []
    for headers in (demo, a, b):
        api.headers.update(headers)
        assert api.get("/api/farms").json() == []
        assert (
            api.post(
                "/api/farms", json={**profile, "owner_id": actors["first"]}
            ).status_code
            == 422
        )
        fid = api.post("/api/farms", json=profile).json()["id"]
        url = f"/api/farms/{fid}"
        ranking = api.post(url + "/recommend", json=climate).json()["id"]
        selection = dict(ranking=ranking, crop="rice", sowing="2026-06-01")
        cid = api.post(url + "/cycles", json=selection).json()["id"]
        assert api.get(url).json()["cycles"][0]["id"] == cid
        ids.append((fid, selection, cid))
    for index, headers in enumerate((demo, a, b)):
        api.headers.update(headers)
        assert [f["id"] for f in api.get("/api/farms").json()] == [ids[index][0]]
        for j, (fid, selection, cid) in enumerate(ids):
            if j == index:
                continue
            url = f"/api/farms/{fid}"
            assert api.get(url).status_code == 404
            assert api.put(url, json=profile).status_code == 404
            assert api.post(url + "/conditions").status_code == 404
            assert api.post(url + "/cycles", json=selection).status_code == 404
            assert api.post(f"/api/cycles/{cid}/weather").status_code == 404
        assert api.get("/api/admin").status_code == 403
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from fasalrakshak_live.farms")) == 0
    api.post("/api/demo/logout", headers=demo)
    assert api.get("/api/farms", headers=demo).status_code == 401
    print("PostgreSQL account, cycle, entry and demo isolation passed")
    engine.dispose()
    admin.dispose()


if __name__ == "__main__":
    with pgserver.get_server(
        Path(tempfile.mkdtemp()) / "cluster", cleanup_mode="stop"
    ) as server:
        exercise(server.get_uri())
