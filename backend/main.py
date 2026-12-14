import hashlib
import hmac
import json
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

import httpx
import joblib
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from sqlalchemy import JSON, ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import field

Path("data").mkdir(exist_ok=True)
engine = create_engine(os.getenv("FASAL_DB", "sqlite:///data/farms.db"))
if engine.name == "sqlite":

    @event.listens_for(engine, "connect")
    def protect(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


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


Base.metadata.create_all(engine)
app = FastAPI(title="FasalRakshak")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def local_only(request: Request, call_next):
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and request.headers.get("sec-fetch-site") == "cross-site"
    ):
        from fastapi.responses import JSONResponse

        return JSONResponse({"detail": "Use the local workspace"}, status_code=403)
    return await call_next(request)


def db():
    with Session(engine, expire_on_commit=False) as s:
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
        return self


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
    return dict(status="ok", today=now().date(), model=artifact_ready())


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
    f = get(s, Farm, c.farm).profile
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
        ),
        cid,
    )


@app.post("/api/cycles/{cid}/weather")
def weather(cid: int, s: DB) -> EntryView:
    c = get(s, Cycle, cid)
    f = get(s, Farm, c.farm).profile
    lat, lon = f["lat"], f["lon"]
    if lat is None:
        raise HTTPException(422, "Add coordinates in Farms or use a manual reading.")
    cfg = s.get(Setting, "config")
    if cfg and not cfg.value["online"]:
        raise HTTPException(503, "Online weather disabled. Enter a manual reading.")
    last = s.scalar(
        select(Entry)
        .where(Entry.cycle == cid, Entry.kind == "weather")
        .order_by(Entry.id.desc())
    )
    if (
        last
        and last.data.get("lat") == lat
        and last.data.get("lon") == lon
        and now() - datetime.fromisoformat(last.stamp) < timedelta(minutes=15)
        and last.data["time"][:10] == str(now().date())
    ):
        return last
    try:
        data = field.fetch(lat, lon, now().date())
    except (httpx.HTTPError, KeyError, ValueError, TypeError, IndexError):
        raise HTTPException(
            503, "Weather unavailable or outdated. Use a manual reading below."
        )
    return record(s, c.farm, "weather", data, cid)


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
    return record(
        s, c.farm, "estimate", calculate(get(s, Farm, c.farm).profile, p), cid
    )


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
    inventory: dict
    model: dict
    config: Config
    records: list[Reference]
    loaded: bool


@app.get("/api/admin", dependencies=[Depends(admin)])
def info(s: DB) -> AdminView:
    inventory = json.loads(Path("reports/inventory.json").read_text())
    for name, data in inventory.items():
        path = Path("data/raw") / name
        data["status"] = (
            (
                "Match"
                if hashlib.sha256(path.read_bytes()).hexdigest() == data["sha256"]
                else "Changed"
            )
            if path.exists()
            else "Missing"
        )
    cfg = s.get(Setting, "config")
    return AdminView(
        inventory=inventory,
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
