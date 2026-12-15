import unicodedata
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache

import httpx
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

rice_source = "https://www.sameti.org/Guidelines/FFS_Guide_Rice.pdf#page=10"
rain_source = "https://mausam.imd.gov.in/ahmedabad/mcdata/state.pdf#page=3"
guide = "https://mausam.imd.gov.in/backend/assets/aiwfb_pdf/03dbed4ac120c0311013cec6c194d95c.pdf#page=14"


def calendar(plan, today):
    start = date.fromisoformat(plan["sowing"])
    steps = [(0, "Record sowing")]
    stage = "No reference stages"
    if plan["crop"] == "rice":
        steps += [
            (45, "Check reproductive transition"),
            (80, "Observe grain ripening"),
            (110, "Review maturity before harvest"),
        ]
        stage = next(
            name
            for end, name in [
                (45, "Vegetative"),
                (80, "Reproductive"),
                (110, "Ripening"),
                (9999999, "Check maturity"),
            ]
            if (today - start).days < end
        )
    return dict(
        stage="Before sowing" if today < start else stage,
        tasks=[dict(title=t, due=str(start + timedelta(days=d))) for d, t in steps],
        reference=rice_source if len(steps) > 1 else None,
    )


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    temperature: float = Field(ge=-90, le=65)
    humidity: float = Field(ge=0, le=100)
    wind: float | None = Field(None, ge=0, le=500)
    rain: float = Field(ge=0, le=5000)


def _place_key(name):
    # GeoNames may use diacritics such as Kolhāpur, while IMD uses KOLHAPUR.
    return "".join(
        c for c in unicodedata.normalize("NFKD", name.casefold()) if c.isalnum()
    )


@lru_cache(maxsize=1)
def _district_names():
    rows = pd.read_csv(
        "data/raw/district wise rainfall normal.csv",
        usecols=["STATE_UT_NAME", "DISTRICT"],
    )
    return {(_place_key(s), _place_key(d)) for s, d in rows.itertuples(index=False)}


def _district(state, county, city):
    # Match within the same state. Divisions can cover several districts.
    state_key = _place_key(state)
    state_key = {
        "odisha": "orissa",
        "uttarakhand": "uttaranchal",
        "chhattisgarh": "chatisgarh",
        "puducherry": "pondicherry",
        "himachalpradesh": "himachal",
    }.get(state_key, state_key)
    for name in (county.removesuffix(" District"), city):
        key = _place_key(name)
        if not key or key.endswith("division"):
            continue
        if key == "bangaloreurban" and state_key == "karnataka":
            key = "bangaloreurb"
        if (state_key, key) in _district_names():
            return name
    return ""


def nearby(lat, lon):
    import reverse_geocode
    from backend.air import distance

    place = reverse_geocode.get((lat, lon))
    if place["country_code"] != "IN" or distance(lat, lon, place) > 30:
        return {}
    state, city = place.get("state", ""), place["city"]
    try:
        district = _district(state, place.get("county", ""), city)
    except FileNotFoundError:
        district = ""
    return dict(city=city, state=state, district=district)


def matches(data, profile):
    if data["source"] == "Manual" and data["location"] != profile["district"]:
        return False
    return ("lat" not in data and data["source"] == "Manual") or (
        data.get("lat"),
        data.get("lon"),
    ) == (profile["lat"], profile["lon"])


def forecast_params(lat, lon):
    return dict(
        latitude=lat,
        longitude=lon,
        timezone="Asia/Kolkata",
        current="temperature_2m,relative_humidity_2m,wind_speed_10m,rain",
        daily="temperature_2m_max,temperature_2m_min,rain_sum",
        forecast_days=5,
    )


def fetch(lat, lon, today):
    data = (
        httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params=forecast_params(lat, lon),
            headers={
                "Accept": "application/json",
                "User-Agent": "FasalRakshak/1.0 (college demo)",
            },
            timeout=10,
        )
        .raise_for_status()
        .json()
    )
    return parse_forecast(data, lat, lon, today)


def parse_forecast(data, lat, lon, today):
    c = data["current"]
    d = data["daily"]
    stamp = datetime.fromisoformat(c["time"])
    local = datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)
    if (
        stamp.date() != today
        or d["time"][0] != str(today)
        or not timedelta(minutes=-15) <= local - stamp <= timedelta(hours=2)
    ):
        raise ValueError()
    current = Reading(
        temperature=c["temperature_2m"],
        humidity=c["relative_humidity_2m"],
        wind=c["wind_speed_10m"],
        rain=c["rain"],
    )
    forecast = []
    for i in range(5):
        lo, hi, rain = [
            float(d[k][i])
            for k in ("temperature_2m_min", "temperature_2m_max", "rain_sum")
        ]
        if not (
            -90 <= lo <= hi <= 65
            and 0 <= rain <= 5000
            and d["time"][i] == str(today + timedelta(days=i))
        ):
            raise ValueError()
        forecast.append(dict(day=d["time"][i], low=lo, high=hi, rain=rain))
    return dict(
        **current.model_dump(),
        source="Open-Meteo",
        time=c["time"],
        forecast=forecast,
        lat=lat,
        lon=lon,
    )


@lru_cache
def historical():
    from pathlib import Path
    import json

    archive = Path("deploy/rainfall.json")
    if (
        archive.is_file()
        and not Path("data/raw/rainfall in india 1901-2015.csv").exists()
    ):
        return json.loads(archive.read_text())
    d = pd.read_csv("data/raw/rainfall in india 1901-2015.csv")
    return {
        k: [
            [int(t.YEAR), None if pd.isna(t.ANNUAL) else float(t.ANNUAL)]
            for t in g.sort_values("YEAR").itertuples()
        ]
        for k, g in d.groupby("SUBDIVISION")
    }


def assess(plan, entries, today, profile):
    def last(kind):
        return next((e for e in entries if e.kind == kind), None)

    weather = last("weather")
    obs = last("note")
    risks = []
    if weather and not matches(weather.data, profile.model_dump()):
        weather = None
    if weather and weather.data["time"][:10] == str(today):
        data = weather.data
        days = (
            data["forecast"]
            if data["source"] == "Open-Meteo"
            else [dict(day=str(today), rain=data["rain"])]
        )
        for d in days:
            if d["rain"] >= 64.5:
                stage = calendar(plan, date.fromisoformat(d["day"]))["stage"]
                risks.append(
                    dict(
                        title="Heavy rain or stronger",
                        stage=stage,
                        day=d["day"],
                        reason=f"{data['source']} · {d['rain']} mm in 24 h meets the IMD heavy rain threshold of 64.5 mm. Excess water may collect in fields.",
                        action="Check local warnings and drainage outlets. Ask your extension officer whether excess water needs draining."
                        + (
                            " Review storage for harvested produce."
                            if stage in ["Ripening", "Check maturity"]
                            else ""
                        ),
                        source=rain_source,
                        guide=guide,
                    )
                )
        status = "Daily rainfall screened. A clear screen cannot rule out other risks."
    else:
        status = (
            "No weather update dated today. Add a 24-hour reading or fetch a forecast."
        )
    if (
        obs
        and obs.data["condition"] == "Standing water"
        and obs.stamp[:10] == str(today)
    ):
        risks.append(
            dict(
                title="Review standing water",
                stage=calendar(plan, today)["stage"],
                day=str(today),
                reason="Your latest field observation reports standing water. This can be intentional in rice.",
                action="Check whether the level is expected for this stage. Consult local guidance before draining.",
                source=guide,
                guide=guide,
            )
        )
    return dict(status=status, risks=risks)
