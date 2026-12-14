import {createRoot} from 'react-dom/client'
import {useState,useEffect} from 'react'
async function api(path:string,body?:any,method=body?'POST':'GET',token=''){
 const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json','X-Admin':token},body:JSON.stringify(body)})
 const d=await r.json()
 if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:d.detail?.map((x:any)=>x.loc.slice(1).join(' ')+' '+x.msg).join(', ')||'Request failed')
 return d
}
type Row=Record<string,any>
type Spec=[string,string,string|string[],number?,number?]
const profile:Spec[]=[['name','Farm name','text'],['farmer','Farmer name','text'],['state','State','text'],['district','District','text'],['area','Cultivated area','number',0.000001,100000],['unit','Area unit',['ha','acre']],['soil','Soil type','text'],['irrigation','Irrigation',['Unknown','Available','Rainfed']],['season','Season',['Kharif','Rabi','Zaid','Other']],['lat','Latitude?','number',-90,90],['lon','Longitude?','number',-180,180],['N','Nitrogen?','number'],['P','Phosphorus?','number'],['K','Potassium?','number'],['ph','Soil pH?','number',0,14]]
function Fields({fields,data={}}:{fields:Spec[],data?:Row}){
return <div className="fields">{fields.map(([k,l,t,min=0,max=1e9])=>{
const props={name:k,required:!l.endsWith('?'),defaultValue:data[k]??''}
return <label key={k}>{l.replace('?',' (optional)')}{Array.isArray(t)?<select {...props}>{t.map(a=><option key={a}>{a}</option>)}</select>:<input {...props} type={t} maxLength={120} {...t==='number'?{step:'any',min,max}:{}}/>}</label>})}</div>}
function values(f:HTMLFormElement){return Object.fromEntries([...new FormData(f)].map(([k,v])=>[k,v===''?null:v]))}
import '@fontsource-variable/manrope'
import './style.css'
import {Sprout,LayoutDashboard,LandPlot,CalendarDays,CloudSun,ShieldCheck,Lightbulb,ChartNoAxesCombined,NotebookText,Settings2,ArrowRight,Menu,X,Plus,MapPin,ChevronRight,Leaf,Check,Download} from 'lucide-react'
const pages=['Overview','Farms','Plan','Manage','Monitor','Predict','Act','Assess','Reports','Administration']
const icons=[LayoutDashboard,LandPlot,Sprout,CalendarDays,CloudSun,ShieldCheck,Lightbulb,ChartNoAxesCombined,NotebookText,Settings2]
const titles=['Farm overview','Farm profiles','Crop recommendation','Cultivation planner','Weather & observations','Risk assessment','Field advisory','Yield & finances','Cycle reports','Administration']
const caption=['','', 'Compare crops','Plan activities','Track conditions','Review risks','Explore options','Estimate returns']
const money=(x:number)=>x.toLocaleString('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2})
const day=(s:string)=>new Date(s.slice(0,10)+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})
const sample={name:'Sahyadri Farm',farmer:'Demo farmer',state:'Maharashtra',district:'Pune',area:2,unit:'ha',soil:'Loam',irrigation:'Available',season:'Kharif',lat:18.52,lon:73.86,N:90,P:42,K:43,ph:6.5}
const climate:Spec[]=[['temperature','Temperature (°C)','number',-60,65],['humidity','Humidity (%)','number',0,100],['rainfall','Rainfall (mm)','number']]
function App(){
const [farms,setFarms]=useState<Row[]>([]),[w,work]=useState<Row>(),[id,setId]=useState(Number(localStorage.farm)||0),[cid,cycle]=useState(0),[page,show]=useState(0),[menu,toggle]=useState(false),[busy,wait]=useState(true),[error,fail]=useState(''),[success,ok]=useState(''),[adding,add]=useState(false),[demo,fill]=useState(false)
const go=(n:number)=>{show(n);toggle(false);fail('');ok('');fill(false);add(false);window.scrollTo(0,0)}
async function run(fn:()=>Promise<void>,msg=''){
wait(true);fail('');ok('')
try{await fn();ok(msg)}catch(e){fail(e instanceof Error?e.message:'Unable to save')}finally{wait(false)}}
async function load(i=id){
 const list=await api('farms');setFarms(list)
 const n=list.find((a:Row)=>a.id===i)?.id||list[0]?.id||0
 const data=n?await api('farms/'+n):undefined
 if(n!==id)cycle(0)
 work(data);setId(n);localStorage.farm=n
}
useEffect(()=>{run(()=>load())},[])
const f=w?.profile,c=w?.cycles.find((x:Row)=>x.id===cid)||w?.cycles[0],plan=c?.plan
const entries:Row[]=w?.entries||[],ranks=entries.filter(x=>x.kind==='ranking'),rank=ranks[0],hist=entries.filter(x=>x.cycle===c?.id),latest=(k:string)=>hist.find(x=>x.kind===k)?.data
const path='farms/'+id,base='cycles/'+c?.id+'/'
function form(fields:Spec[],label:string,submit:(v:Row)=>Promise<void>,data:Row={},key='',extra?:React.ReactNode){
return <form key={label+key+id} onSubmit={e=>{e.preventDefault();const el=e.currentTarget,v=values(el);run(async()=>{await submit(v);if(el.isConnected)el.reset()},'Saved successfully')}}><Fields fields={fields} data={data}/>{extra}<button disabled={busy}>{label}<ArrowRight size={17}/></button></form>}
function next(n:number){return <button className="link" onClick={()=>go(n)}>{titles[n]} <ChevronRight size={17}/></button>}
const profileCard=<article><div className="row"><h2>{!f||adding?'Create a farm':'Edit farm'}</h2>{(!f||adding)?<button className="soft" onClick={()=>fill(!demo)}>{demo?'Clear example':'Use example inputs'}</button>:<button className="soft" onClick={()=>add(true)}><Plus size={16}/>New farm</button>}</div>
<p>{demo?'Illustrative inputs for a local demonstration. ':''}Coordinates enable weather lookup. N, P, K and pH are needed for crop ranking. Use benchmark values only where the scale matches.</p>
{form(profile,'Save farm',async v=>{const a=await api(adding||!id?'farms':path,v,adding||!id?'POST':'PUT');await load(a.id);go(0)},demo?sample:adding?{}:f,String(demo)+adding)}
{adding&&<button className="link" onClick={()=>{add(false);fill(false)}}>Cancel</button>}</article>
const hero=<section className="hero"><small><Leaf size={16}/> {f?f.season+' season':'Your farm workspace'}</small><h1>{f?f.name:'Welcome to FasalRakshak'}</h1><p>{f?<><MapPin size={16}/> {f.district}, {f.state} · {f.area} {f.unit}</>:'From choosing a crop to estimating your harvest, keep every field decision in one place.'}</p>{f&&<button onClick={()=>go(c?3:2)}>{c?'View cultivation plan':'Find suitable crops'} <ArrowRight size={17}/></button>}</section>
const ranking=(r:Row)=><article key={r.id}><small>{day(r.stamp)} · {r.data.season} · {r.data.model}</small><h2>Ranked candidates</h2>
<p>{Object.entries(r.data.inputs).map(([k,v])=>k+' '+v).join(' · ')}</p>
{r.data.choices.map((a:Row,i:number)=><div className="candidate" key={a.crop}><b>{i+1}. {a.crop}</b><strong>{(a.score*100).toFixed(1)}% model support</strong><p>Typical training row (medians) · pH {a.median.ph} · {a.median.temperature} °C · {a.median.humidity}% humidity · {a.median.rainfall} mm</p></div>)}
<p>Model support measures agreement with benchmark labels. It cannot guarantee success. Season, variety and district suitability are untested. Only rice has a reference calendar.</p>
{form([['crop','Crop',r.data.choices.map((a:Row)=>a.crop)],['sowing','Sowing date','date']],'Start new cycle',async v=>{const a=await api(path+'/cycles',{...v,ranking:r.id});await load();cycle(a.id);go(3)},{sowing:w?.today},String(r.id))}</article>
const planning=<><article><h2>Soil & climate</h2><p>{['N','P','K','ph'].map(k=>k+' '+(f?.[k]??'missing')).join(' · ')} {next(1)}</p><p>Enter representative climate inputs. The benchmark does not specify nutrient units or rainfall duration. Avoid substituting today’s rain.</p>
<details><summary>Training ranges</summary>{Object.entries(w?.ranges||{}).map(([k,a]:any)=><p key={k}>{k} · {a[0].toFixed(3)} – {a[1].toFixed(3)}</p>)}</details>
{form(climate,'Rank crops',async v=>{await api(path+'/recommend',v);await load()},rank?.data.inputs,String(rank?.id))}</article>{ranks.map(ranking)}</>
/* modules */
const dashboard=<>{hero}<div className="grid">{[plan?.crop||'No crop selected',rank?.data.choices[0].crop||'No ranking yet'].map((x,i)=><article key={i}><small>{i?'Top candidate':'Selected crop'}</small><h2>{x}</h2>{next(i||!c?2:3)}</article>)}</div></>
const modules=[dashboard,profileCard,planning]
return <div className="shell"><aside className={menu?'open':''}><div className="brand"><Sprout/>FasalRakshak<button className="mobile" aria-label="Close" onClick={()=>toggle(false)}><X/></button></div>
{pages.map((p,i)=>{const Icon=icons[i];return <div key={p}>{[0,2,8].includes(i)&&<small>{i===0?'Workspace':i===2?'Crop cycle':'Records & tools'}</small>}<button className={page===i?'active':''} onClick={()=>go(i)}><Icon size={19}/>{p}{caption[i]&&<span>{caption[i]}</span>}</button></div>})}<footer><i/> Local workspace</footer></aside>
<main><header><button className="mobile" aria-label="Navigation" onClick={()=>toggle(true)}><Menu/></button><h2>{titles[page]}</h2>{id>0&&<select aria-label="Selected farm" value={id} disabled={busy} onChange={e=>{const n=+e.target.value;run(async()=>{await load(n);go(0)})}}>{farms.map(x=><option key={x.id} value={x.id}>{x.profile.name}</option>)}</select>}</header>
<div className="content" key={page+'-'+id+'-'+c?.id}>
{error&&<p role="alert">{error} <button className="link" onClick={()=>run(()=>load())}>Reload data</button></p>}{success&&<p role="status">{success}</p>}{busy&&<progress/>}
{c&&page!==1&&page!==9&&<div className="row context"><small>Active view</small><select aria-label="Viewed cycle" value={c.id} onChange={e=>cycle(+e.target.value)}>{w?.cycles.map((a:Row)=><option key={a.id} value={a.id}>#{a.id} · {a.plan.crop} · {day(a.plan.sowing)} · {a.plan.season}</option>)}</select></div>}
{!f&&page!==9?(!busy&&<>{hero}{profileCard}</>):page>=3&&page<=8&&!c?<article><h2>Start a crop cycle</h2><p>Select a crop and sowing date in Plan first.</p>{next(2)}</article>:modules[page]}
</div></main></div>}
createRoot(document.getElementById('root')!).render(<App/>)

