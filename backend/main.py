import os, secrets, hmac, json
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, ConfigDict, model_validator
from sqlalchemy import create_engine, ForeignKey, JSON, select, event
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped, Session

Path('data').mkdir(exist_ok=True)
engine=create_engine(os.getenv('FASAL_DB','sqlite:///data/farms.db'))
if engine.name=='sqlite':
 @event.listens_for(engine,'connect')
 def protect(conn,_): conn.execute('PRAGMA foreign_keys=ON')

class Base(DeclarativeBase): pass
class Farm(Base):
 __tablename__='farms'
 id:Mapped[int]=mapped_column(primary_key=True)
 profile:Mapped[dict]=mapped_column(JSON)
class Cycle(Base):
 __tablename__='cycles'
 id:Mapped[int]=mapped_column(primary_key=True)
 farm:Mapped[int]=mapped_column(ForeignKey('farms.id'))
 plan:Mapped[dict]=mapped_column(JSON)
class Entry(Base):
 __tablename__='entries'
 id:Mapped[int]=mapped_column(primary_key=True)
 farm:Mapped[int]=mapped_column(ForeignKey('farms.id'))
 cycle:Mapped[int|None]=mapped_column(ForeignKey('cycles.id'))
 kind:Mapped[str]
 stamp:Mapped[str]
 data:Mapped[dict]=mapped_column(JSON)
class Setting(Base):
 __tablename__='settings'
 key:Mapped[str]=mapped_column(primary_key=True)
 value:Mapped[dict]=mapped_column(JSON)
Base.metadata.create_all(engine)
app=FastAPI(title='FasalRakshak')
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])
def db():
 with Session(engine,expire_on_commit=False) as s: yield s
DB=Annotated[Session,Depends(db)]
class Input(BaseModel):
 model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,allow_inf_nan=False)
Text=Annotated[str,Field(min_length=1,max_length=120)]
Value=Annotated[float,Field(ge=0,le=1e9)]
class Profile(Input):
 name:Text
 farmer:Text
 state:Text
 district:Text
 area:float=Field(gt=0,le=100000)
 unit:Literal['ha','acre']
 soil:Text
 irrigation:Text
 season:Text
 lat:float|None=Field(None,ge=-90,le=90)
 lon:float|None=Field(None,ge=-180,le=180)
 N:Value|None=None
 P:Value|None=None
 K:Value|None=None
 ph:float|None=Field(None,ge=0,le=14)
 @model_validator(mode='after')
 def pair(self):
  if (self.lat is None)!=(self.lon is None): raise ValueError('Enter both coordinates or leave both empty')
  return self
class FarmView(BaseModel):
 id:int
 profile:Profile
def get(s,table,i):
 obj=s.get(table,i)
 if not obj: raise HTTPException(404,'Record unavailable')
 return obj
def now():return datetime.now(timezone(timedelta(hours=5,minutes=30)))
@app.get('/api/health')
def health()->dict:
 return dict(status='ok',today=now().date())
@app.get('/api/farms')
def farms(s:DB)->list[FarmView]:return list(s.scalars(select(Farm).order_by(Farm.id)))
@app.post('/api/farms')
def create(p:Profile,s:DB)->FarmView:
 f=Farm(profile=p.model_dump());s.add(f);s.commit();return f
@app.put('/api/farms/{fid}')
def edit(fid:int,p:Profile,s:DB)->FarmView:
 f=get(s,Farm,fid);f.profile=p.model_dump();s.commit();return f

def serve():
 if Path('frontend/dist').exists():app.mount('/',StaticFiles(directory='frontend/dist',html=True))
serve()
