import hmac
import json
import logging
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Annotated, Literal

import httpx
import joblib
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from sqlalchemy import JSON, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import air, datasets, field, yields
from backend.accounts import Accounts, bind_actor, verify_policies
from backend.database import LIVE_SCHEMA, check_postgres, database_url, open_engine

Path("data").mkdir(exist_ok=True)
engine = open_engine(database_url())
storage = "PostgreSQL" if engine.name == "postgresql" else "SQLite"


class Base(DeclarativeBase):
    pass


class Farm(Base):
    __tablename__ = "farms"
    id: Mapped[int] = mapped_column(primary_key=True)
    profile: Mapped[dict] = mapped_column(JSON)


class Cycle(Base):
    __tablename__ = "cycles"
    id: Mapped[int] = mapped_column(primary_key=True)
    farm: Mapped[int] = mapped_column(ForeignKey("farms.id"))
    plan: Mapped[dict] = mapped_column(JSON)


class Entry(Base):
    __tablename__ = "entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    farm: Mapped[int] = mapped_column(ForeignKey("farms.id"))
    cycle: Mapped[int | None] = mapped_column(ForeignKey("cycles.id"))
    kind: Mapped[str]
    stamp: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)


if engine.name == "sqlite":
    Base.metadata.create_all(engine)
else:
    check_postgres(engine)


accounts = None
if (
    engine.get_execution_options().get("schema_translate_map", {}).get(None)
    == LIVE_SCHEMA
):
    verify_policies(engine)
    accounts = Accounts.hosted(engine)


def local_only(request: Request):
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and request.headers.get("sec-fetch-site") == "cross-site"
    ):
        raise HTTPException(403, "Use the local workspace")
    if accounts and request.scope["endpoint"] not in (access, demo_login, demo_logout):
        request.state.actor = accounts.actor(request.headers.get("authorization", ""))


app = FastAPI(title="FasalRakshak", dependencies=[Depends(local_only)])
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    + (
        [os.environ["RENDER_EXTERNAL_HOSTNAME"]]
        if os.getenv("RENDER_EXTERNAL_HOSTNAME")
        else []
    ),
)


@app.get("/api/access")
def access():
    if accounts:
        return {"hosted": True, "url": accounts.url, "key": accounts.key}
    return {"hosted": False}


@app.post("/api/demo/login")
def demo_login(payload: dict):
    if not accounts or not isinstance(payload.get("password"), str):
        raise HTTPException(400, "Enter the demo password.")
    return accounts.demo_login(payload["password"])


@app.post("/api/demo/logout")
def demo_logout(request: Request):
    if accounts:
        accounts.demo_logout(
            request.headers.get("authorization", "").removeprefix("Demo ")
        )
    return {"ok": True}


def db(request: Request):
    with Session(engine, expire_on_commit=False) as s:
        if accounts:
            bind_actor(s, request.state.actor)
        yield s


DB = Annotated[Session, Depends(db)]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


Text = Annotated[str, Field(min_length=1, max_length=120)]
Value = Annotated[float, Field(ge=0, le=1e9)]


class Profile(Input):
    name: Text
    farmer: Text
    state: Text
    district: Text
    area: float = Field(gt=0, le=100000)
    unit: Literal["ha", "acre"]
    soil: Text
    irrigation: Text
    season: Text
    auto_weather: bool = False
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    N: Value | None = None
    P: Value | None = None
    K: Value | None = None
    ph: float | None = Field(None, ge=0, le=14)

    @model_validator(mode="after")
    def pair(self):
        if (self.lat is None) != (self.lon is None):
            raise ValueError("Enter both coordinates or leave both empty")
        if self.auto_weather and self.lat is None:
            raise ValueError(
                "Choose farm coordinates before enabling automatic updates."
            )
        return self


class Coordinates(Input):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


@app.post("/api/location")
def locate(point: Coordinates) -> dict:
    # Resolve locally. POST avoids coordinates in server access logs.
    return field.nearby(point.lat, point.lon)


class FarmView(BaseModel):
    id: int
    profile: Profile


def get(s, table, i):
    obj = s.get(table, i)
    if not obj:
        raise HTTPException(404, "Record unavailable")
    return obj


def now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


@app.get("/api/health")
def health() -> dict:
    return dict(
        status="ok", today=now().date(), model=artifact_ready(), database=storage
    )


@app.get("/api/farms")
def farms(s: DB) -> list[FarmView]:
    return list(s.scalars(select(Farm).order_by(Farm.id)))


@app.post("/api/farms")
def create(p: Profile, s: DB) -> FarmView:
    f = Farm(profile=p.model_dump())
    s.add(f)
    s.commit()
    return f


@app.put("/api/farms/{fid}")
def edit(fid: int, p: Profile, s: DB) -> FarmView:
    f = get(s, Farm, fid)
    f.profile = p.model_dump()
    s.commit()
    return f


def serve():
    if Path("frontend/dist").exists():
        app.mount("/", StaticFiles(directory="frontend/dist", html=True))


@lru_cache
def model():
    return joblib.load("ml/models/crop.joblib")


def report():
    return json.loads(Path("reports/model.json").read_text())


class Climate(Input):
    temperature: float = Field(ge=-60, le=65)
    humidity: float = Field(ge=0, le=100)
    rainfall: float = Field(ge=0, le=10000)


def record(s, fid, kind, data, cid=None):
    e = Entry(
        farm=fid,
        cycle=cid,
        kind=kind,
        data=data,
        stamp=now().isoformat(timespec="seconds"),
    )
    s.add(e)
    s.commit()
    return e


class EntryView(BaseModel):
    id: int
    kind: str
    stamp: str
    data: dict
    cycle: int | None


@app.post("/api/farms/{fid}/recommend")
def recommend(fid: int, p: Climate, s: DB) -> EntryView:
    f = get(s, Farm, fid).profile
    x = {k: f[k] for k in ["N", "P", "K", "ph"]} | p.model_dump()
    if None in x.values():
        raise HTTPException(
            422, "Complete N, P, K and pH in Farms before ranking crops."
        )
    info = report()
    outside = [k for k, (lo, hi) in info["ranges"].items() if not lo <= x[k] <= hi]
    if outside:
        raise HTTPException(
            422, "Outside training ranges. Check " + ", ".join(outside) + " and units."
        )
    if not artifact_ready():
        raise HTTPException(503, "Model unavailable. Run train_models.bat and restart.")
    m = model()
    scores = m.predict_proba(pd.DataFrame([x], columns=m.feature_names_in_))[0]
    choices = [
        dict(
            crop=str(m.classes_[i]),
            score=float(scores[i]),
            median=info["medians"][m.classes_[i]],
        )
        for i in scores.argsort()[::-1][:3]
        if scores[i] > 0
    ]
    return record(
        s,
        fid,
        "ranking",
        dict(inputs=x, season=f["season"], choices=choices, model=info["winner"]),
    )


class Selection(Input):
    ranking: int
    crop: Text
    sowing: date = Field(ge=date(1900, 1, 1), le=date(2100, 12, 31))


class CycleView(BaseModel):
    @computed_field
    @property
    def schedule(self) -> dict:
        return field.calendar(self.plan, now().date())

    id: int
    plan: dict


@app.post("/api/farms/{fid}/cycles")
def start(fid: int, p: Selection, s: DB) -> CycleView:
    e = get(s, Entry, p.ranking)
    if (
        e.farm != fid
        or e.kind != "ranking"
        or p.crop not in [a["crop"] for a in e.data["choices"]]
    ):
        raise HTTPException(422, "Select a candidate from this farm")
    cycle = Cycle(
        farm=fid, plan=p.model_dump(mode="json") | dict(season=e.data["season"])
    )
    s.add(cycle)
    s.commit()
    return cycle


class Workspace(BaseModel):
    @computed_field
    @property
    def yield_estimates(self) -> dict:
        return {
            cycle.id: yields.suggest(
                self.profile.state,
                self.profile.district,
                cycle.plan["crop"],
                cycle.plan["sowing"],
            )
            for cycle in self.cycles
        }

    @computed_field
    @property
    def alerts(self) -> dict:
        return {
            str(c.id): field.assess(
                c.plan,
                [e for e in self.entries if e.cycle == c.id],
                self.today,
                self.profile,
            )
            for c in self.cycles
        }

    profile: Profile
    cycles: list[CycleView]
    entries: list[EntryView]
    today: date
    ranges: dict


@app.get("/api/farms/{fid}")
def workspace(fid: int, s: DB) -> Workspace:
    return Workspace(
        profile=get(s, Farm, fid).profile,
        cycles=[
            CycleView.model_validate(x, from_attributes=True)
            for x in s.scalars(
                select(Cycle).where(Cycle.farm == fid).order_by(Cycle.id.desc())
            )
        ],
        entries=[
            EntryView.model_validate(x, from_attributes=True)
            for x in s.scalars(
                select(Entry).where(Entry.farm == fid).order_by(Entry.id.desc())
            )
        ],
        today=now().date(),
        ranges=report()["ranges"],
    )


class Observation(Input):
    condition: Literal["Normal", "Wilting", "Standing water", "Discoloration", "Other"]
    note: Text


class Task(Input):
    title: Text
    due: date
    done: bool


def log(s, cid, kind, p):
    c = get(s, Cycle, cid)
    return record(s, c.farm, kind, p.model_dump(mode="json"), cid)


@app.post("/api/cycles/{cid}/tasks")
def tasks(cid: int, p: Task, s: DB) -> EntryView:
    return log(s, cid, "task", p)


@app.post("/api/cycles/{cid}/notes")
def notes(cid: int, p: Observation, s: DB) -> EntryView:
    return log(s, cid, "note", p)


@app.post("/api/cycles/{cid}/manual")
def manual(cid: int, p: field.Reading, s: DB) -> EntryView:
    c = get(s, Cycle, cid)
    f = s.get(Farm, c.farm, with_for_update=True).profile
    return record(
        s,
        c.farm,
        "weather",
        dict(
            **p.model_dump(),
            time=now().isoformat(timespec="minutes"),
            source="Manual",
            forecast=[],
            location=f["district"],
            lat=f["lat"],
            lon=f["lon"],
        ),
        cid,
    )


def online_profile(s, fid, automatic, lock=False):
    farm = s.get(Farm, fid, with_for_update=lock)
    if not farm:
        raise HTTPException(404, "Farm unavailable")
    f = farm.profile
    if f["lat"] is None:
        raise HTTPException(422, "Add coordinates in Farms or use a manual reading.")
    if automatic and not f.get("auto_weather"):
        raise HTTPException(409, "Automatic updates are off. Check Farms.")
    cfg = s.get(Setting, "config")
    if cfg and not cfg.value["online"]:
        raise HTTPException(503, "Online updates disabled by the administrator.")
    return f


def fetch_weather(f):
    try:
        return field.fetch(f["lat"], f["lon"], now().date())
    except (
        httpx.HTTPError,
        KeyError,
        ValueError,
        TypeError,
        IndexError,
        OverflowError,
    ) as exc:
        status = (
            exc.response.status_code
            if isinstance(exc, httpx.HTTPStatusError)
            else type(exc).__name__
        )
        logging.getLogger("uvicorn.error").warning(
            "Open-Meteo forecast failed (%s)", status
        )
        raise HTTPException(
            503, "Forecast unavailable. Retry or enter a manual reading."
        ) from None


class BrowserForecast(Coordinates):
    report: dict
    previous: int | None = None


def browser_reading(f, reading):
    if (f["lat"], f["lon"]) != (reading.lat, reading.lon):
        raise HTTPException(409, "Farm location changed. Refresh the page.")
    try:
        data = reading.report
        if (
            data["utc_offset_seconds"] != 19800
            or data["current_units"]["temperature_2m"] != "°C"
        ):
            raise ValueError()
        if air.distance(reading.lat, reading.lon, data) > 50:
            raise ValueError()
        result = field.parse_forecast(data, reading.lat, reading.lon, now().date())
        result["via"] = "browser"
        return result
    except (KeyError, ValueError, TypeError, IndexError, OverflowError, AttributeError):
        raise HTTPException(
            422, "Weather data is incomplete or outdated. Try again later."
        ) from None


@app.post("/api/farms/{fid}/preview")
def browser_preview(
    fid: int, reading: BrowserForecast, s: DB, automatic: bool = True
) -> dict:
    return browser_reading(online_profile(s, fid, automatic), reading)


# Small per-process cache for model air data and pre-cycle weather previews.
_locks = [Lock() for _ in range(32)]
_cache = {}


@app.post("/api/farms/{fid}/conditions")
def conditions(fid: int, s: DB, automatic: bool = True, preview: bool = False) -> dict:
    profile = online_profile(s, fid, automatic)
    s.rollback()
    key = (fid, profile["lat"], profile["lon"], profile["state"], preview, now().date())
    with _locks[fid % len(_locks)]:
        cached = _cache.get(key)
        if automatic and cached and monotonic() - cached[0] < 900:
            return cached[1]
        result = {"air": air.fetch(profile)}
        if preview:
            try:
                result["weather"] = fetch_weather(profile)
            except HTTPException as exc:
                result["error"] = exc.detail
                result["browser"] = field.forecast_params(
                    profile["lat"], profile["lon"]
                )
        if len(_cache) >= 128:
            _cache.pop(next(iter(_cache)), None)
        _cache[key] = (monotonic(), result)
        return result


def latest_reading(s, cid):
    return s.scalar(
        select(Entry)
        .where(Entry.cycle == cid, Entry.kind == "weather")
        .order_by(Entry.id.desc())
        .limit(1)
    )


def current_cycle(s, fid, cid):
    if (
        s.scalar(
            select(Cycle.id).where(Cycle.farm == fid).order_by(Cycle.id.desc()).limit(1)
        )
        != cid
    ):
        raise HTTPException(409, "Automatic updates only apply to the newest cycle.")


@app.post("/api/cycles/{cid}/weather")
def weather(
    cid: int,
    s: DB,
    automatic: bool = False,
    refresh: bool = False,
    allow_browser: bool = False,
    payload: dict | None = None,
) -> EntryView | dict:
    fid = get(s, Cycle, cid).farm
    f = online_profile(s, fid, automatic)
    if automatic:
        current_cycle(s, fid, cid)
    last = latest_reading(s, cid)
    last_id = last.id if last else None
    if (
        last
        and last.data["time"][:10] == str(now().date())
        and field.matches(last.data, f)
    ):
        if automatic and last.data["source"] == "Manual":
            return last
        if (
            (automatic or not refresh)
            and last.data["source"] == "Open-Meteo"
            and (now() - datetime.fromisoformat(last.stamp) < timedelta(minutes=15))
        ):
            return last
    # Release the database connection during external I/O. Recheck before writing.
    s.rollback()
    if payload:
        try:
            fallback = BrowserForecast.model_validate(payload)
        except ValueError:
            raise HTTPException(422, "Invalid forecast response.") from None
        if fallback.previous != last_id:
            raise HTTPException(
                409, "Weather changed during refresh. Reload to see the latest reading."
            )
        data = browser_reading(f, fallback)
    else:
        try:
            data = fetch_weather(f)
        except HTTPException:
            if not allow_browser:
                raise
            return dict(
                browser=field.forecast_params(f["lat"], f["lon"]), previous=last_id
            )
    fresh = online_profile(s, fid, automatic, lock=True)
    if (fresh["lat"], fresh["lon"]) != (f["lat"], f["lon"]):
        raise HTTPException(409, "Farm location changed. Please refresh.")
    if automatic:
        current_cycle(s, fid, cid)
    latest = latest_reading(s, cid)
    if latest and (latest.id != last_id or latest.data == data):
        return latest
    return record(s, fid, "weather", data, cid)


@app.get("/api/history")
def history() -> dict:
    try:
        return field.historical()
    except OSError:
        raise HTTPException(503, "Historical CSV unavailable")


class Estimate(Input):
    yield_rate: float = Field(ge=0, le=1000000)
    yield_unit: Literal["t/ha", "kg/ha", "quintal/ha", "kg/acre"]
    price: Value
    price_unit: Literal["INR/kg", "INR/quintal", "INR/tonne"]
    seed: Value
    fertilizer: Value
    labour: Value
    irrigation: Value
    transport: Value
    other: Value


def calculate(f, p):
    area = Decimal(str(f["area"]))
    factor = Decimal("0.40468564224")
    ha = area if f["unit"] == "ha" else area * factor
    rate = Decimal(str(p.yield_rate))
    kg = (
        (area if f["unit"] == "acre" else area / factor) * rate
        if p.yield_unit == "kg/acre"
        else ha * rate * {"t/ha": 1000, "kg/ha": 1, "quintal/ha": 100}[p.yield_unit]
    )
    revenue = (
        kg
        * Decimal(str(p.price))
        / {"INR/kg": 1, "INR/quintal": 100, "INR/tonne": 1000}[p.price_unit]
    )
    costs = {
        k: v
        for k, v in p.model_dump().items()
        if k in ("seed", "fertilizer", "labour", "irrigation", "transport", "other")
    }
    cost = sum(Decimal(str(x)) for x in costs.values())
    net = revenue - cost
    return dict(
        inputs=p.model_dump(),
        area=f["area"],
        unit=f["unit"],
        costs=costs,
        kg=float(kg),
        cost=float(cost),
        revenue=float(revenue),
        net=float(net),
        roi=float(net * 100 / cost) if cost else None,
        breakeven=float(cost / kg) if kg else None,
    )


@app.post("/api/cycles/{cid}/estimates")
def estimates(cid: int, p: Estimate, s: DB) -> EntryView:
    c = get(s, Cycle, cid)
    profile = get(s, Farm, c.farm).profile
    data = calculate(profile, p)
    baseline = yields.suggest(
        profile["state"], profile["district"], c.plan["crop"], c.plan["sowing"]
    )
    if (
        baseline
        and p.yield_unit == "t/ha"
        and p.yield_rate == round(baseline["kg_per_ha"] / 1000, 5)
    ):
        data["district_baseline"] = dict(
            baseline,
            state=profile["state"],
            district=profile["district"],
            crop=c.plan["crop"],
        )
    return record(s, c.farm, "estimate", data, cid)


def admin(x_admin: str = Header(default="")):
    token = os.environ.get("FASAL_ADMIN")
    if not token and Path("data/admin.key").exists():
        token = Path("data/admin.key").read_text().strip()
    if not token or not hmac.compare_digest(token.encode(), x_admin.encode()):
        raise HTTPException(403, "Invalid administrator key")


class Config(Input):
    online: bool


class Reference(Input):
    name: Text
    note: Text
    verified: bool


class AdminView(BaseModel):
    database: str
    inventory: dict
    model: dict
    config: Config
    records: list[Reference]
    loaded: bool


@app.get("/api/admin", dependencies=[Depends(admin)])
def info(s: DB) -> AdminView:
    cfg = s.get(Setting, "config")
    return AdminView(
        database=storage,
        inventory=datasets.inventory(),
        model=report(),
        loaded=artifact_ready(),
        config=cfg.value if cfg else dict(online=True),
        records=[
            a.value for a in s.scalars(select(Setting).where(Setting.key != "config"))
        ],
    )


def artifact_ready():
    try:
        model()
        return True
    except (OSError, ValueError, EOFError):
        return False


@app.put("/api/admin/config", dependencies=[Depends(admin)])
def configure(p: Config, s: DB) -> Config:
    s.merge(Setting(key="config", value=p.model_dump()))
    s.commit()
    return p


@app.put("/api/admin/references", dependencies=[Depends(admin)])
def reference(p: Reference, s: DB) -> Reference:
    s.merge(Setting(key="ref:" + p.name, value=p.model_dump()))
    s.commit()
    return p


@app.delete("/api/admin/references", dependencies=[Depends(admin)])
def remove(name: str, s: DB) -> dict:
    s.delete(get(s, Setting, "ref:" + name))
    s.commit()
    return dict(removed=name)


serve()
