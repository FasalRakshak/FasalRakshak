# FasalRakshak

FasalRakshak is a B.Tech minor project for planning and reviewing a crop cycle. A React and TypeScript interface connects to a local FastAPI server. The app uses SQLite by default and supports a shared PostgreSQL workspace through Supabase.

## Run from a GitHub clone

Use Windows x64 with Python 3.11 and the Python launcher, Node.js 24 and pnpm 11. Run commands in PowerShell from the repository root. The first setup needs internet access.

1. The four CSVs in [data/raw](data/raw) come with the clone. Review [dataset credits and licenses](DATASET_LICENSES.md) before reuse. The combined yield file includes ICRISAT material for non-commercial use. Check the original files with `.venv/Scripts/python.exe -m backend.datasets` after setup.

2. Install dependencies, build the interface and train the local crop model.

   ~~~powershell
   .\setup.bat
   ~~~

3. Start the application. Use the URL printed in the console, usually [http://127.0.0.1:8000](http://127.0.0.1:8000). Keep the console open and press Ctrl+C to stop.

   ~~~powershell
   .\start.bat
   ~~~

For subsequent launches, use **start.bat**. For a prepared Windows team ZIP, follow [READ ME FIRST.txt](READ%20ME%20FIRST.txt) and use **FIRST_RUN.bat**. The ZIP includes the trained model, input data and compiled interface.

## Try the six stages

Select **Use example inputs** and **Save farm**. In Plan, enter 21 °C, 82% humidity and 203 mm representative rainfall. Choose rice to see the reference calendar.

| Stage | What you can do |
| --- | --- |
| Plan | Rank crops with the trained classifier and choose a sowing date. |
| Manage | Review activities and mark tasks complete. |
| Monitor | Check weather and air quality or save manual field readings. |
| Predict | Review rainfall and standing-water alerts. |
| Act | Inspect the reasons for alerts and possible responses. |
| Assess | Review the editable historical yield for supported districts and crops, then enter prices and costs. See [coverage and validation](docs/DATASETS.md). |

See the [college demonstration](docs/DEMO.md) and [viva guide](docs/VIVA.md). Only crop ranking uses machine learning. The rice calendar is indicative, weather alerts use reference rules, and harvest estimates depend on the values you enter. Seek local expert guidance before agricultural use.

## Configuration and privacy

- A new installation starts with an empty local workspace. [Supabase setup](docs/SUPABASE.md) is optional. Keep the app on a trusted PC. It has no separate farmer accounts.
- To get automatic conditions, open **Farms**, confirm the location, opt into updates and save. Open-Meteo works without a station key. See [location and station setup](docs/CONDITIONS.md) for OpenAQ and data.gov.in.
- [.env.example](.env.example) lists optional process variables. The application does not load dotenv files. Use the Windows connection tools for private credentials.
- Git excludes additional CSVs, local records, keys, local training outputs, dependencies and builds. The hosted demo includes an approved copy of the trained model and annual rainfall summaries in deploy/. Share only authorized data and keep your working folder private. Review staged changes before publishing.

## Development

Run **run_tests.bat** after setup for backend tests, the production build and Chrome checks at desktop and mobile widths. The tests use a temporary SQLite workspace. See [setup and troubleshooting](docs/SETUP.md), [API](docs/API.md), [architecture](docs/ARCHITECTURE.md), [interface guide](docs/DESIGN_SYSTEM.md), [model evidence](docs/ML_MODELS.md) and [test results](docs/TESTING.md).

## Render college demonstration

The Docker service runs backend.demo on the free plan. Choose **Sign up** to register with Supabase Auth or **Sign in** to return to your private farms. Use **Sign out** in the navigation menu before leaving a shared device. Use **Open shared demo** and the presenter's original password for the two example farms. Anyone with that password can edit the demo records. Use fictional data and sample coordinates there. Personal accounts start empty. The desktop workspace stays separate.

Configure FASAL_LIVE_DB and SUPABASE_PUBLISHABLE_KEY as described in [Supabase setup](docs/SUPABASE.md#render-workspace). With email confirmation disabled for a demonstration, an email address is an unverified identifier. Enable confirmation and configure SMTP before relying on address ownership or password recovery.

For a new service, use render.yaml and set DEMO_PASSWORD to a unique random password of at least 16 characters in the dashboard. A secret file named demo-password takes precedence. Use one service per demo. The readiness check is /readyz. Manual deployments use main. The hosted app uses Open-Meteo without private station credentials. In Farms, select **Use my location** to suggest a state and district. Confirm the names before saving. Enter the district manually when no reliable match is available. Administration requires a separately configured FASAL_ADMIN. The model checksum in Dockerfile must be updated when intentionally replacing the trusted artifact.
