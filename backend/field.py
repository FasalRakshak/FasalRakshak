from datetime import date,timedelta,datetime
import httpx
from pydantic import BaseModel,Field,ConfigDict
from functools import lru_cache
import pandas as pd
rice_source='https://www.sameti.org/Guidelines/FFS_Guide_Rice.pdf#page=10'
rain_source='https://mausam.imd.gov.in/ahmedabad/mcdata/state.pdf#page=3'
guide='https://mausam.imd.gov.in/backend/assets/aiwfb_pdf/03dbed4ac120c0311013cec6c194d95c.pdf#page=14'
def calendar(plan,today):
 start=date.fromisoformat(plan['sowing'])
 steps=[(0,'Record sowing')]
 stage='No reference stages'
 if plan['crop']=='rice':
  steps+=[(45,'Check reproductive transition'),(80,'Observe grain ripening'),(110,'Review maturity before harvest')]
  stage=next(name for end,name in [(45,'Vegetative'),(80,'Reproductive'),(110,'Ripening'),(9999999,'Check maturity')] if (today-start).days<end)
 return dict(stage='Before sowing' if today<start else stage,tasks=[dict(title=t,due=str(start+timedelta(days=d))) for d,t in steps],reference=rice_source if len(steps)>1 else None)
class Reading(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
 temperature:float=Field(ge=-90,le=65)
 humidity:float=Field(ge=0,le=100)
 wind:float|None=Field(None,ge=0,le=500)
 rain:float=Field(ge=0,le=5000)
def fetch(lat,lon,today):
 params=dict(latitude=lat,longitude=lon,timezone='Asia/Kolkata',current='temperature_2m,relative_humidity_2m,wind_speed_10m,rain',daily='temperature_2m_max,temperature_2m_min,rain_sum',forecast_days=5)
 data=httpx.get('https://api.open-meteo.com/v1/forecast',params=params,timeout=6).raise_for_status().json()
 c=data['current'];d=data['daily']
 stamp=datetime.fromisoformat(c['time'])
 if stamp.date()!=today or d['time'][0]!=str(today):raise ValueError()
 current=Reading(temperature=c['temperature_2m'],humidity=c['relative_humidity_2m'],wind=c['wind_speed_10m'],rain=c['rain'])
 forecast=[]
 for i in range(5):
  lo,hi,rain=[float(d[k][i]) for k in ('temperature_2m_min','temperature_2m_max','rain_sum')]
  if not (-90<=lo<=hi<=65 and 0<=rain<=5000 and d['time'][i]==str(today+timedelta(days=i))):raise ValueError()
  forecast.append(dict(day=d['time'][i],low=lo,high=hi,rain=rain))
 return dict(**current.model_dump(),source='Open-Meteo',time=c['time'],forecast=forecast,lat=lat,lon=lon)
@lru_cache
def historical():
 d=pd.read_csv('data/raw/rainfall in india 1901-2015.csv')
 return {k:[[int(t.YEAR),None if pd.isna(t.ANNUAL) else float(t.ANNUAL)] for t in g.sort_values('YEAR').itertuples()] for k,g in d.groupby('SUBDIVISION')}
