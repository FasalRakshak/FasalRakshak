# Local REST API

Base http://127.0.0.1:8000/api. JSON bodies, ISO dates, successful responses use 200. Full schemas are generated at /openapi.json. One trusted local farmer workspace. Administration requires X-Admin on every request.

| Method and path | Request → result |
|---|---|
| GET /health | status, IST date, model availability and database type |
| POST /location | lat, lon → local Indian city, state and possible district suggestion or empty object |
| POST /farms/{fid}/conditions | empty object → air readings, optionally a weather preview |
| GET /farms | array of id and profile |
| POST /farms, PUT /farms/{fid} | full Profile → saved id and profile |
| GET /farms/{fid} | profile, cycles with schedules, entries, alerts keyed by cycle, date and training ranges |
| POST /farms/{fid}/recommend | temperature, humidity, rainfall → ranking entry |
| POST /farms/{fid}/cycles | ranking ID, crop, sowing → cycle with schedule |
| POST /cycles/{cid}/tasks | title, due, done → task entry |
| POST /cycles/{cid}/notes | condition, note → note entry |
| POST /cycles/{cid}/manual | temperature, humidity, rain, optional wind → weather entry |
| POST /cycles/{cid}/weather | empty object → cached or new forecast entry |
| POST /cycles/{cid}/estimates | yield_rate, yield_unit, price, price_unit, seed, fertilizer, labour, irrigation, transport, other → estimate entry |
| GET /history | subdivision → year and annual pairs with null for missing totals |
| GET /admin | inventory, model, config, records, loaded |
| PUT /admin/config | online boolean → config |
| PUT /admin/references | name, note, verified boolean → upserted record |
| DELETE /admin/references?name=Rice | removed key name |

Entry returns id, kind, stamp, cycle and data. Unexpected input fields are rejected. pH 0–14, humidity 0–100, positive area, finite nonnegative costs, paired coordinates. Error detail is text or a validation list. 403 for invalid admin credentials or cross-site writes, 404 for unknown record, 422 for validation, 503 for unavailable weather or model.

~~~powershell
$api='http://127.0.0.1:8000/api'
$f=Invoke-RestMethod "$api/farms" -Method Post -ContentType application/json -Body '{"name":"Sample","farmer":"Demo","state":"Maharashtra","district":"Pune","area":2,"unit":"ha","soil":"Loam","season":"Kharif","irrigation":"Available","N":90,"P":42,"K":43,"ph":6.5}'
Invoke-RestMethod "$api/farms/$($f.id)/recommend" -Method Post -ContentType application/json -Body '{"temperature":21,"humidity":82,"rainfall":203}'
~~~

## Automatic updates

Profile accepts auto_weather (boolean, defaults to false and requires both coordinates when true). POST /farms/{fid}/conditions defaults to automatic=true and preview=false. Use preview=true before opening a cycle to include unsaved weather. Automatic calls reuse a 15-minute process cache. Use automatic=false for a user-requested refresh. Air contains model and optional openaq and cpcb results, each with a timestamp or error. Provider keys are backend-only.

POST /cycles/{cid}/weather defaults to the original explicit request. automatic=true requires consent and the newest cycle, protects today’s manual reading and reuses recent saved forecasts. refresh=true on an explicit request bypasses the 15-minute cache. Both endpoints enforce the admin online setting. A 409 indicates stale location, missing opt-in or historical automatic request. POST /cycles/{cid}/manual works offline. See [conditions](CONDITIONS.md).

## Hosted access

GET /api/access returns the workspace mode and, on Render, public Auth configuration. Personal clients send a Supabase access token as Authorization Bearer. POST /api/demo/login with a password returns a shared demo token. Use Authorization Demo with that token until POST /api/demo/logout or expiration. Other hosted API requests require authentication. Missing sessions return 401 and inaccessible farm records return 404. Administrator routes also require X-Admin.

16 December 2026. GET /api/farms/{fid} includes yield_estimates keyed by cycle ID. Values contain kg_per_ha and years or null for insufficient history. An estimate matching the suggested t/ha rate records district_baseline in its saved data.
