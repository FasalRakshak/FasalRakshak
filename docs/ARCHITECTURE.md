# Architecture

One loopback Uvicorn process serves both the Vite build and FastAPI. React uses component state, a named page map and localStorage for the last farm ID. The newest cycle opens by default. Switching the active view selects archived cycles. The request helper reloads saved data after mutations.

~~~mermaid
flowchart LR
 CSV[Raw CSVs] --> A[Audit]
 A --> M[Stratified training]
 M --> J[Saved pipeline and reports]
 UI[React forms and views] --> API[FastAPI validation]
 J --> API
 API <--> DB[(Supabase PostgreSQL or local SQLite)]
 API --> F[Calendar and risk rules]
 API --> E[Financial calculator]
 API -->|Optional coordinates| W[Open-Meteo]
 API --> UI
~~~

The data layer stores original files and farm records. Preparation checks inputs, feature order and training ranges. The decision layer computes candidates, reference dates, weather flags and finances. Presentation combines these with dated assumptions.

- frontend/forms.tsx handles transport, input definitions and common fields. main.tsx assembles navigation, dashboard, six views, history, text export and administrator views. system.css and style.css define the Liquid Glass interface over the locally bundled sunset-farm.png. glass.tsx contains reusable charts, weather panels and dialogs. See DESIGN_SYSTEM.md for interaction patterns.
- backend/main.py owns schemas, persistence, routes, inference, policy and calculations. field.py isolates reference stages, external weather, archive and risk evaluation. backend/tests uses temporary SQLite.
- ml/audit.py and train.py are offline commands. reports stores their JSON evidence. ml/models holds the ignored fitted pipeline.
- scripts contains launch, build and compiled browser tests. reference holds private report copies and local test evidence.

PLAN appends a ranking. Selection references it by ID. Subsequent writes carry the cycle ID. MANAGE merges generated tasks with the newest matching activity update. MONITOR adds observations and snapshots. PREDICT and ACT recompute on read for the IST date. ASSESS stores an immutable cost and area snapshot. Export gathers the viewed cycle locally.

The browser requests a single location on a user click. frontend/conditions.tsx schedules the selected farm’s opt-in refresh. backend/field.py resolves nearby town names locally. backend/air.py queries independent air sources concurrently and reads private station credentials. Conditions and weather use separate requests. Weather releases the database connection during network access and checks the location, opt-in, newest cycle and intervening readings before appending. See [conditions](CONDITIONS.md).
