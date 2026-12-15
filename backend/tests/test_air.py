"""Provider contracts with synthetic station data only."""

import sys
from datetime import datetime, timedelta, timezone

import pytest

from backend import air

profile = {"lat": 18.52, "lon": 73.86, "state": "Maharashtra"}


def test_station_contracts(monkeypatch):
    now = datetime.now(air.IST)
    coordinates = dict(latitude=18.521, longitude=73.857)
    pm = dict(name="pm25", units="µg/m³")

    def get(url, **options):
        if url == air.MODEL:
            return {
                "current": dict(time=now.isoformat(), us_aqi=55, pm2_5=14.3, pm10=26)
            }
        if url == air.GOV:
            params = options["params"]
            assert (
                params["api-key"] == "gov-test"
                and params["filters[state]"] == "Maharashtra"
            )
            station = dict(
                station="Gov",
                **coordinates,
                pollutant_id="PM2.5",
                avg_value="26",
                last_update=now.strftime("%d-%m-%Y %H:%M:%S"),
            )
            return dict(
                records=[
                    dict(station, latitude=0),
                    dict(station, avg_value="NA"),
                    station,
                ]
            )
        assert options["headers"] == {"X-API-Key": "aq-test"}
        if url == air.OPENAQ + "/locations":
            assert options["params"]["radius"] == 25000
            return dict(
                results=[
                    dict(
                        id=23,
                        name="Example",
                        coordinates=coordinates,
                        sensors=[dict(id=13, parameter=pm)],
                    )
                ]
            )
        assert url == air.OPENAQ + "/locations/23/latest"
        date = {"utc": now.astimezone(timezone.utc).isoformat()}
        return dict(
            results=[
                dict(sensorsId=1, value=200, datetime=date),
                dict(sensorsId=13, value=17.8, datetime=date),
            ]
        )

    monkeypatch.setattr(air, "get", get)
    monkeypatch.setattr(
        air, "keys", lambda: dict(OPENAQ="aq-test", DATAGOVIN="gov-test")
    )
    data = air.fetch(profile)
    assert data["openaq"]["station"] == "Example" and data["openaq"]["value"] == 17.8
    assert data["openaq"]["time"] == now.isoformat(timespec="minutes")
    assert data["cpcb"]["station"] == "Gov" and data["cpcb"]["value"] == 26
    assert data["model"]["aqi"] == 55
    assert "-test" not in str(data)


def test_stale_missing_and_failed_providers(monkeypatch):
    def fail(*args, **kwargs):
        raise air.httpx.TimeoutException("private-test")

    monkeypatch.setattr(air, "get", fail)
    monkeypatch.setattr(air, "keys", lambda: {})
    assert list(air.fetch(profile)) == ["model"]
    monkeypatch.setattr(air, "keys", lambda: {"OPENAQ": "private-test"})
    monkeypatch.setattr(
        air,
        "model",
        lambda p: air.recent((datetime.now(air.IST) - timedelta(hours=4)).isoformat()),
    )
    data = air.fetch(profile)
    assert "error" in data["openaq"] and "error" in data["model"]
    assert "private-test" not in str(data)
    monkeypatch.setattr(air, "get", lambda *a, **kw: {"results": []})
    assert "25 km" in air.fetch(profile)["openaq"]["error"]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows DPAPI")
def test_station_secrets(tmp_path, monkeypatch):
    from scripts import station_keys

    key_file = tmp_path / "stations.bin"
    for module in [air, station_keys]:
        monkeypatch.setattr(module, "KEY_FILE", key_file)
    for k in ["OPENAQ", "DATAGOVIN"]:
        monkeypatch.delenv(k + "_API_KEY", raising=False)
    monkeypatch.setattr(
        station_keys, "get", lambda *a, **k: {"results": [], "records": []}
    )
    station_keys.verify_and_save("OPENAQ", "sample-token-one")
    station_keys.verify_and_save("DATAGOVIN", "sample-token-two")
    assert b"sample-token" not in key_file.read_bytes()
    assert air.keys() == dict(OPENAQ="sample-token-one", DATAGOVIN="sample-token-two")
    monkeypatch.setattr(station_keys, "get", lambda *a, **k: {})
    with pytest.raises(ValueError):
        station_keys.verify_and_save("OPENAQ", "bad")
    assert air.keys()["OPENAQ"] == "sample-token-one"


def test_provider_json_request(monkeypatch):
    def response(url, headers, timeout, **options):
        assert headers["User-Agent"].startswith("FasalRakshak/")
        assert headers["Accept"] == "application/json"
        if url == air.OPENAQ:
            assert headers["X-API-Key"] == "fixture"
        else:
            assert "X-API-Key" not in headers
        return air.httpx.Response(
            200, json={"ok": True}, request=air.httpx.Request("GET", url)
        )

    monkeypatch.setattr(air.httpx, "get", response)
    assert air.get(air.OPENAQ, headers={"X-API-Key": "fixture"})["ok"]
    assert air.get(air.GOV)["ok"]
