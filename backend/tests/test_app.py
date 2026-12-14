import os
import tempfile
from pathlib import Path

os.environ["FASAL_DB"] = (
    "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()
)
os.environ["FASAL_ADMIN"] = "test-only"
from fastapi.testclient import TestClient

from backend.main import app

c = TestClient(app)
farm = dict(
    name="Demo",
    farmer="Example",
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


def test_farms():
    assert c.get("/api/health").status_code == 200
    for bad in [{}, dict(farm, area=-1), dict(farm, ph=15), dict(farm, lat=18)]:
        assert c.post("/api/farms", json=bad).status_code == 422
    i = c.post("/api/farms", json=farm).json()["id"]
    assert c.put(f"/api/farms/{i}", json=dict(farm, name="Updated")).status_code == 200
    assert c.get("/api/farms").json()[-1]["profile"]["name"] == "Updated"


climate = dict(temperature=21, humidity=82, rainfall=203)


def plant():
    i = c.post("/api/farms", json=farm).json()["id"]
    url = f"/api/farms/{i}"
    e = c.post(url + "/recommend", json=climate).json()
    assert e["data"]["choices"][0]["crop"] == "rice"
    p = dict(ranking=e["id"], crop="rice", sowing="2026-06-01")
    assert c.post(url + "/cycles", json=dict(p, crop="invalid")).status_code == 422
    j = c.post(url + "/cycles", json=p).json()["id"]
    return url, j


def test_plan():
    url, j = plant()
    assert c.get(url).json()["cycles"][0]["id"] == j
    assert (
        c.post(url + "/recommend", json=dict(climate, rainfall=500)).status_code == 422
    )
    assert c.post(url + "/recommend", json={}).status_code == 422


from datetime import date

from backend import field


def test_calendar():
    p = dict(crop="rice", sowing="2026-06-01")
    a = field.calendar(p, date(2026, 7, 16))
    assert a["stage"] == "Reproductive" and a["tasks"][-1]["due"] == "2026-09-19"
    assert not field.calendar(dict(p, crop="jute"), date.today())["reference"]


def test_monitor(monkeypatch):
    url, j = plant()
    base = f"/api/cycles/{j}/"
    assert c.post(base + "weather").status_code == 422
    c.put(url, json=dict(farm, lat=18, lon=73))

    def offline(*args):
        raise field.httpx.TimeoutException("timeout")

    monkeypatch.setattr(field, "fetch", offline)
    assert c.post(base + "weather").status_code == 503
    for k, p in [
        ("manual", dict(temperature=25, humidity=80, rain=65)),
        ("notes", dict(condition="Normal", note="Field visited")),
        ("tasks", dict(title="Inspect", due="2026-06-02", done=True)),
    ]:
        assert c.post(base + k, json=p).status_code == 200
    assert [e["kind"] for e in c.get(url).json()["entries"]][:3] == [
        "task",
        "note",
        "weather",
    ]
    assert len(c.get("/api/history").json()) == 36


def test_risk():
    url, j = plant()

    def alerts():
        return c.get(url).json()["alerts"][str(j)]

    assert "No weather" in alerts()["status"]
    for mm, n in [(64.4, 0), (64.5, 1), (204.5, 1)]:
        assert c.post(
            f"/api/cycles/{j}/manual", json=dict(temperature=23, humidity=90, rain=mm)
        ).is_success
        a = alerts()["risks"]
        assert len(a) == n
        if n:
            assert "drainage" in a[0]["action"]
    c.post(
        f"/api/cycles/{j}/notes", json=dict(condition="Standing water", note="Review")
    )
    assert len(alerts()["risks"]) == 2


budget = dict(
    yield_rate=3,
    yield_unit="t/ha",
    price=20,
    price_unit="INR/kg",
    seed=50000,
    labour=0,
    fertilizer=0,
    irrigation=0,
    transport=0,
    other=0,
)


def test_finance():
    url, j = plant()

    def post(**kw):
        return c.post(f"/api/cycles/{j}/estimates", json=dict(budget, **kw))

    a = post().json()["data"]
    assert (a["kg"], a["cost"], a["revenue"], a["net"], a["roi"]) == (
        6000,
        50000,
        120000,
        70000,
        140,
    )
    assert post(yield_rate=0).json()["data"]["breakeven"] is None
    assert post(seed=0).json()["data"]["roi"] is None
    assert post(price=0).json()["data"]["net"] == -50000
    assert post(price=-1).status_code == 422
    assert (
        post(
            price_unit="INR/quintal", price=2000, yield_unit="quintal/ha", yield_rate=30
        ).json()["data"]["net"]
        == 70000
    )
    c.put(url, json=dict(farm, unit="acre"))
    assert abs(post().json()["data"]["kg"] - 2428.11385) < 0.001
    assert post(yield_unit="kg/acre").json()["data"]["kg"] == 6


def test_admin():
    headers = {"X-Admin": "test-only"}
    assert c.get("/api/admin").status_code == 403
    assert c.put("/api/admin/config", json=dict(online=False)).status_code == 403
    assert c.get("/api/admin", headers=headers).json()["loaded"]
    for value in (False, True):
        assert c.put(
            "/api/admin/config", headers=headers, json=dict(online=value)
        ).is_success
    for verified in (False, True):
        assert c.put(
            "/api/admin/references",
            headers=headers,
            json=dict(name="Rice", note="IR64", verified=verified),
        ).is_success
    assert c.delete("/api/admin/references?name=Rice", headers=headers).is_success


def test_cache_and_location(monkeypatch):
    from backend.main import now

    url, j = plant()
    c.put(url, json=dict(farm, lat=18, lon=73))
    calls = []

    def sample(lat, lon, today):
        calls.append(today)
        return dict(
            source="Open-Meteo",
            lat=lat,
            lon=lon,
            time=now().isoformat(),
            temperature=20,
            humidity=85,
            rain=0,
            wind=5,
            forecast=[dict(day=str(today), rain=70, high=28, low=18)],
        )

    monkeypatch.setattr(field, "fetch", sample)
    for _ in range(2):
        assert c.post(f"/api/cycles/{j}/weather").is_success
    assert len(calls) == 1
    assert c.get(url).json()["alerts"][str(j)]["risks"]
    c.put(url, json=dict(farm, lat=20, lon=74))
    assert not c.get(url).json()["alerts"][str(j)]["risks"]


def test_isolation():
    url, j = plant()
    url2, j2 = plant()
    e = c.get(url).json()["entries"][0]
    assert (
        c.post(
            url2 + "/cycles",
            json=dict(ranking=e["id"], crop="rice", sowing="2026-06-01"),
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/api/farms", json=farm, headers={"sec-fetch-site": "cross-site"}
        ).status_code
        == 403
    )
    c.put(url, json=dict(farm, N=None))
    assert c.post(url + "/recommend", json=climate).status_code == 422
    assert (
        c.post(
            f"/api/cycles/{j2}/manual", json=dict(rain=-3, humidity=105, temperature=10)
        ).status_code
        == 422
    )


def test_reopen_database():
    import subprocess
    import sys

    url, j = plant()
    script = """
from backend.main import app
from fastapi.testclient import TestClient
import sys
result = TestClient(app).get(sys.argv[1]).json()
assert result['cycles'][0]['id'] == int(sys.argv[2])
assert result['entries'][0]['data']['choices'][0]['crop'] == 'rice'
"""
    subprocess.run([sys.executable, "-c", script, url, str(j)], check=True, timeout=45)
