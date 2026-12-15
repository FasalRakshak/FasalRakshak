# Database

With SQLite, SQLAlchemy creates missing tables and enables foreign keys on connect. Default file data/farms.db. Connected installations use PostgreSQL through the private fasalrakshak schema. See [Supabase](SUPABASE.md).

~~~mermaid
erDiagram
 FARMS ||--o{ CYCLES : owns
 FARMS ||--o{ ENTRIES : records
 CYCLES o|--o{ ENTRIES : groups
 FARMS { int id PK
 json profile }
 CYCLES { int id PK
 int farm FK
 json plan }
 ENTRIES { int id PK
 int farm FK
 int cycle FK
 string kind
 string stamp
 json data }
 SETTINGS { string key PK
 json value }
~~~

- farms.profile contains farmer and farm name, state, district, lat/lon pair, area and unit, soil, irrigation, season, optional N/P/K and pH.
- cycles.plan stores crop, ISO sowing date, ranking entry ID and season copied at selection. API checks ranking kind, farm ownership and membership. Ranking pointer is application-enforced.
- entries are append-only. cycle is nullable for rankings. Other kinds are task, note, weather and estimate. Data includes inputs and results. stamp is ISO IST and descending ID gives newest records first. Title plus due date identifies a task within a cycle.
- settings uses config for online access and ref: prefixed keys for unique reference names. The administrator key stays outside the database.

Fields are non-null except the optional cycle link and optional values inside JSON. Application models validate JSON. Profiles are editable. Historical inputs and estimates retain their own snapshots. PostgreSQL uses JSONB for payloads and a separate restricted backend login per installation.

The optional auto_weather preference lives in farms.profile JSON and defaults to false on older records. No migration is required. New manual weather entries retain coordinates as well as district. Older manual entries use the district alone. Forecasts append to the active cycle. Air and pre-cycle previews are transient. Station keys stay on the backend computer outside the database.
