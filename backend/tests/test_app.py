import os,tempfile
from pathlib import Path
os.environ['FASAL_DB']='sqlite:///'+(Path(tempfile.mkdtemp())/'test.db').as_posix()
os.environ['FASAL_ADMIN']='test-only'
from backend.main import app
from fastapi.testclient import TestClient
c=TestClient(app)
farm=dict(name='Demo',farmer='Example',state='Maharashtra',district='Pune',area=2,unit='ha',soil='Loam',season='Kharif',irrigation='Available',N=90,P=42,K=43,ph=6.5)
def test_farms():
 assert c.get('/api/health').status_code==200
 for bad in [{},dict(farm,area=-1),dict(farm,ph=15),dict(farm,lat=18)]:
  assert c.post('/api/farms',json=bad).status_code==422
 i=c.post('/api/farms',json=farm).json()['id']
 assert c.put(f'/api/farms/{i}',json=dict(farm,name='Updated')).status_code==200
 assert c.get('/api/farms').json()[-1]['profile']['name']=='Updated'

climate=dict(temperature=21,humidity=82,rainfall=203)
def plant():
 i=c.post('/api/farms',json=farm).json()['id']
 url=f'/api/farms/{i}'
 e=c.post(url+'/recommend',json=climate).json()
 assert e['data']['choices'][0]['crop']=='rice'
 p=dict(ranking=e['id'],crop='rice',sowing='2026-06-01')
 assert c.post(url+'/cycles',json=dict(p,crop='invalid')).status_code==422
 j=c.post(url+'/cycles',json=p).json()['id']
 return url,j
def test_plan():
 url,j=plant()
 assert c.get(url).json()['cycles'][0]['id']==j
 assert c.post(url+'/recommend',json=dict(climate,rainfall=500)).status_code==422
 assert c.post(url+'/recommend',json={}).status_code==422
