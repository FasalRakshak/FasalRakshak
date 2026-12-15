import os
import tempfile
from datetime import date
from pathlib import Path

os.environ["FASAL_DB"] = (
    "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()
)
os.environ["FASAL_ADMIN"] = "test-only"
from fastapi.testclient import TestClient

from backend import field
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

    estimate = c.get(url).json()["yield_estimates"][str(j)]
    assert estimate == dict(kg_per_ha=1965.2, years=list(range(2013, 2018)))
    auto = post(yield_rate=1.9652).json()["data"]
    assert auto["kg"] == 3930.4 and auto["district_baseline"]["district"] == "Pune"
    a = post().json()["data"]
    assert "district_baseline" not in a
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
    info = c.get("/api/admin", headers=headers).json()
    assert info["loaded"]
    assert len(info["inventory"]) == 4
    assert {row["status"] for row in info["inventory"].values()} == {"Match"}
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


def test_location():
    assert c.post("/api/location", json={"lat": 18.52, "lon": 73.86}).json() == dict(
        city="Pune", state="Maharashtra", district="Pune"
    )
    assert c.post("/api/location", json={"lat": 0, "lon": 0}).json() == {}
    assert c.post("/api/location", json={"lat": 91, "lon": 73}).status_code == 422
    assert c.post("/api/farms", json=dict(farm, auto_weather=True)).status_code == 422


def test_automatic_conditions(monkeypatch):
    from backend.main import air, now

    url, j = plant()
    params = dict(farm, lat=18.52, lon=73.86)
    c.put(url, json=params)
    base = f"/api/cycles/{j}/"
    automatic = base + "weather?automatic=true"
    preview = url + "/conditions?preview=true"
    calls = []

    def forecast(lat, lon, day):
        calls.append("forecast")
        return dict(
            source="Open-Meteo",
            lat=lat,
            lon=lon,
            time=now().isoformat(),
            forecast=[],
            rain=0,
            wind=10,
            humidity=52,
            temperature=24,
        )

    def observe(profile):
        calls.append("air")
        return {"model": {"aqi": 32}}

    monkeypatch.setattr(field, "fetch", forecast)
    monkeypatch.setattr(air, "fetch", observe)
    assert c.post(automatic).status_code == 409
    assert c.post(preview).status_code == 409
    assert not calls
    params["auto_weather"] = True
    assert c.put(url, json=params).is_success
    for _ in range(2):
        data = c.post(preview).json()
        assert data["weather"]["source"] == "Open-Meteo"
        assert data["air"]["model"]["aqi"] == 32
    assert calls == ["air", "forecast"]
    assert len(c.get(url).json()["entries"]) == 1
    assert c.post(automatic).json()["data"]["temperature"] == 24
    assert c.post(automatic).is_success
    assert calls.count("forecast") == 2
    manual = c.post(
        base + "manual", json=dict(rain=65, temperature=27, humidity=80)
    ).json()
    assert c.post(automatic).json()["id"] == manual["id"]
    assert calls.count("forecast") == 2
    assert (
        c.post(base + "weather?refresh=true").json()["data"]["source"] == "Open-Meteo"
    )
    assert calls.count("forecast") == 3
    headers = {"X-Admin": "test-only"}
    try:
        c.put("/api/admin/config", headers=headers, json={"online": False})
        assert c.post(automatic).status_code == 503
        assert c.post(preview + "&automatic=false").status_code == 503
        assert c.post(
            base + "manual", json=dict(rain=75, temperature=24, humidity=78)
        ).is_success
    finally:
        c.put("/api/admin/config", headers=headers, json={"online": True})
    c.put(url, json=dict(params, lat=18.57))
    assert not c.get(url).json()["alerts"][str(j)]["risks"]
    assert c.post(automatic).json()["data"]["lat"] == 18.57
    e = c.get(url).json()["entries"][-1]
    assert c.post(
        url + "/cycles", json=dict(ranking=e["id"], crop="rice", sowing="2026-06-01")
    ).is_success
    assert c.post(automatic).status_code == 409


def test_pending_forecast_does_not_override_changes(monkeypatch):
    from backend.main import now

    url, j = plant()
    params = dict(farm, lat=18.52, lon=73.86, auto_weather=True)
    c.put(url, json=params)
    base = f"/api/cycles/{j}/"

    def concurrent_edit(*args):
        c.put(url, json=dict(params, auto_weather=False))
        return {}

    monkeypatch.setattr(field, "fetch", concurrent_edit)
    assert c.post(base + "weather?automatic=true").status_code == 409

    def concurrent_manual(*args):
        c.post(base + "manual", json=dict(rain=85, temperature=28, humidity=81))
        return dict(
            source="Open-Meteo",
            time=now().isoformat(),
            lat=18.52,
            lon=73.86,
            forecast=[],
        )

    monkeypatch.setattr(field, "fetch", concurrent_manual)
    assert c.post(base + "weather?refresh=true").json()["data"]["source"] == "Manual"


def test_browser_weather_fallback(monkeypatch):
    from datetime import timedelta
    from backend.main import now, air

    url, j = plant()
    point = dict(lat=18.52, lon=73.86)
    c.put(url, json=dict(farm, **point, auto_weather=True))

    def unavailable(*args):
        raise field.httpx.TimeoutException("test")

    monkeypatch.setattr(field, "fetch", unavailable)
    monkeypatch.setattr(air, "fetch", lambda profile: {})
    first = c.post(url + "/conditions?preview=true").json()
    assert first["browser"]["latitude"] == point["lat"]
    t = now().replace(tzinfo=None)
    report = dict(
        latitude=point["lat"],
        longitude=point["lon"],
        utc_offset_seconds=19800,
        current_units={"temperature_2m": "°C"},
        current=dict(
            time=t.isoformat(),
            temperature_2m=24,
            relative_humidity_2m=61,
            wind_speed_10m=4,
            rain=0,
        ),
        daily=dict(
            time=[str(t.date() + timedelta(days=i)) for i in range(5)],
            temperature_2m_min=[17] * 5,
            temperature_2m_max=[29] * 5,
            rain_sum=[0] * 5,
        ),
    )
    payload = dict(**point, report=report)
    assert c.post(url + "/preview", json=payload).json()["temperature"] == 24
    assert c.post(url + "/preview", json=dict(payload, lat=20)).status_code == 409
    assert (
        c.post(
            url + "/preview", json=dict(payload, report=dict(report, latitude=0))
        ).status_code
        == 422
    )
    endpoint = f"/api/cycles/{j}/weather?automatic=true&allow_browser=true"
    assert "browser" in c.post(endpoint, json={}).json()
    assert c.post(endpoint, json=payload).json()["data"]["humidity"] == 61
    c.post(f"/api/cycles/{j}/manual", json=dict(rain=12, humidity=80, temperature=23))
    assert c.post(endpoint, json=payload).json()["data"]["source"] == "Manual"


def test_district_suggestions():
    assert field._district("Maharashtra", "Sangli", "Ashta") == "Sangli"
    assert field._district("Maharashtra", "Pune Division", "Kolhāpur") == "Kolhāpur"
    assert field._district("Maharashtra", "Pune Division", "Pimpri") == ""
    assert (
        field._district("Karnataka", "Bangalore Urban", "Bengaluru")
        == "Bangalore Urban"
    )
    assert field._district("Karnataka", "", "Pune") == ""


def test_yield_coverage():
    from backend.yields import suggest

    for crop in ("rice", "maize", "chickpea"):
        assert max(suggest("Maharashtra", "Pune", crop, "2010-01-01")["years"]) < 2010
    assert suggest("Maharashtra", "Nagpur", "cotton", "2026-01-01")
    assert suggest("Maharashtra", "Pune", "banana", "2026-01-01") is None
    assert suggest("Gujarat", "Pune", "rice", "2026-01-01") is None
    assert suggest("Maharashtra", "Pune", "rice", "1967-01-01") is None
