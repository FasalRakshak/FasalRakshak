"""Optional station observations and independent Open-Meteo air estimates."""

import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

IST = timezone(timedelta(hours=5, minutes=30))
KEY_FILE = Path("data/stations.bin")
RESOURCE = "3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
OPENAQ = "https://api.openaq.org/v3"
GOV = "https://api.data.gov.in/resource/" + RESOURCE
MODEL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def keys():
    saved = {}
    if KEY_FILE.exists():
        import win32crypt

        saved = json.loads(
            win32crypt.CryptUnprotectData(KEY_FILE.read_bytes(), None, None, None, 1)[1]
        )
    return {
        p: os.getenv(p + "_API_KEY") or saved.get(p) for p in ("OPENAQ", "DATAGOVIN")
    }


def get(url, **options):
    headers = {
        "User-Agent": "FasalRakshak/1.0 (college demo)",
        "Accept": "application/json",
    }
    headers.update(options.pop("headers", {}))
    return (
        httpx.get(url, headers=headers, timeout=8 if url == GOV else 5, **options)
        .raise_for_status()
        .json()
    )


def number(v):
    v = float(v)
    if not math.isfinite(v) or not 0 <= v <= 10000:
        raise ValueError()
    return v


def recent(stamp):
    dt = datetime.fromisoformat(stamp)
    local = dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
    if not timedelta(minutes=-10) <= datetime.now(IST) - local <= timedelta(hours=3):
        raise ValueError()
    return local.isoformat(timespec="minutes")


def distance(lat, lon, row):
    a, b = math.radians(float(row["latitude"])), math.radians(lat)
    x = (
        math.sin((a - b) / 2) ** 2
        + math.cos(a)
        * math.cos(b)
        * math.sin(math.radians(float(row["longitude"]) - lon) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(x))


def model(profile):
    current = get(
        MODEL,
        params=dict(
            latitude=profile["lat"],
            longitude=profile["lon"],
            current="us_aqi,pm2_5,pm10",
            timezone="Asia/Kolkata",
        ),
    )["current"]
    return dict(
        time=recent(current["time"]),
        aqi=number(current["us_aqi"]),
        pm25=number(current["pm2_5"]),
        pm10=number(current["pm10"]),
    )


def openaq(profile, key):
    headers = {"X-API-Key": key}
    lat, lon = profile["lat"], profile["lon"]
    sites = get(
        OPENAQ + "/locations",
        headers=headers,
        params=dict(
            coordinates=f"{lat:.4f},{lon:.4f}", radius=25000, parameters_id=2, limit=100
        ),
    )["results"]
    candidates = []
    for site in sites:
        if site.get("isMobile") or not site.get("coordinates"):
            continue
        km = distance(lat, lon, site["coordinates"])
        if km <= 25:
            candidates.append((km, site))
    for km, site in sorted(candidates, key=lambda x: x[0])[:2]:
        sensors = {
            s["id"]
            for s in site["sensors"]
            if s["parameter"]["name"] == "pm25"
            and s["parameter"]["units"] in ("µg/m³", "μg/m³", "ug/m3")
        }
        if not sensors:
            continue
        rows = get(f"{OPENAQ}/locations/{int(site['id'])}/latest", headers=headers)[
            "results"
        ]
        for row in rows:
            if row["sensorsId"] in sensors:
                try:
                    return dict(
                        station=site["name"],
                        km=round(km, 1),
                        value=number(row["value"]),
                        provider=(site.get("provider") or {}).get("name"),
                        time=recent(row["datetime"]["utc"]),
                    )
                except (TypeError, ValueError, KeyError):
                    continue
    return None


def cpcb(profile, key):
    rows = get(
        GOV,
        params={
            "api-key": key,
            "format": "json",
            "filters[state]": profile["state"],
            "filters[pollutant_id]": "PM2.5",
            "limit": 500,
        },
    )["records"]
    candidates = []
    for row in rows:
        try:
            if row["pollutant_id"].upper() != "PM2.5":
                continue
            km = distance(profile["lat"], profile["lon"], row)
            if km <= 25:
                dt = datetime.strptime(row["last_update"], "%d-%m-%Y %H:%M:%S")
                candidates.append(
                    dict(
                        station=row["station"],
                        km=round(km, 1),
                        # The live API uses the field ID, older exports use the name.
                        value=number(row.get("avg_value", row.get("pollutant_avg"))),
                        time=recent(dt.isoformat()),
                    )
                )
        except (KeyError, ValueError, TypeError):
            continue
    return min(candidates, key=lambda x: x["km"], default=None)


def fetch(profile):
    # Never include exceptions, headers or provider URLs in a response.
    try:
        creds = keys()
    except Exception:
        creds = {}
    jobs = {"model": (model, profile)}
    if creds.get("OPENAQ"):
        jobs["openaq"] = (openaq, profile, creds["OPENAQ"])
    if creds.get("DATAGOVIN"):
        jobs["cpcb"] = (cpcb, profile, creds["DATAGOVIN"])
    result = {}
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        tasks = {k: pool.submit(*args) for k, args in jobs.items()}
        for name, task in tasks.items():
            try:
                result[name] = task.result() or {
                    "error": "No recent reading within 25 km."
                }
            except (
                httpx.HTTPError,
                ValueError,
                TypeError,
                KeyError,
                IndexError,
                AttributeError,
                OverflowError,
            ):
                result[name] = {"error": "Data unavailable or out of date."}
    return result
