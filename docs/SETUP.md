# Windows setup

For a prepared installation, double-click start.bat. For a fresh GitHub clone, use the rebuild steps below. Keep its window open. The first launch creates data/admin.key. Open that file privately in a text editor to unlock Administration. Stop the server with Ctrl+C. Use the printed URL. See [Supabase setup](SUPABASE.md) for online storage, credential handling and offline mode. The launcher checks the database, folder and frontend build before reusing a running server. A different copy can open on ports 8001-8009.

## Rebuild

Use Windows x64, Python 3.11 with the py launcher, Node 24 and pnpm 11 on PATH. Chrome is used for tests. Internet is needed for fresh dependencies.

From the repository root, create data/raw and copy the four authorized CSVs listed in [DATASETS.md](DATASETS.md) into it with their exact names. The CSV files are private and excluded from Git. If the training input is missing, setup.bat creates the directory and explains which file is needed. Run the following from PowerShell in the repository root.

~~~powershell
.\setup.bat
.\run_tests.bat
.\start.bat
~~~

Setup creates .venv if absent, installs backend/requirements.txt, installs locked frontend packages, builds the UI, trains if the artifact is missing and initializes the selected database connection. A fresh clone uses SQLite. For explicit steps with dependencies installed

~~~powershell
.\.venv\Scripts\python.exe -c "import backend.main"
.\.venv\Scripts\python.exe -m ml.audit
.\train_models.bat
.\.venv\Scripts\python.exe -m ml.train --evaluate
.\scripts\build.bat
~~~

Stop the server before retraining. Load only trusted local joblib files. Standalone API development uses .\.venv\Scripts\python.exe -m uvicorn backend.main:app. In frontend run pnpm.cmd dev for the optional Vite development proxy.

## Operations

- Home http://127.0.0.1:8000, JSON health http://127.0.0.1:8000/api/health, schema http://127.0.0.1:8000/openapi.json and interactive docs http://127.0.0.1:8000/docs. Swagger assets may require internet. The built application uses local assets.
- Optional process variables FASAL_DB (SQLAlchemy URL), FASAL_ADMIN (private key override), FASAL_NO_BROWSER=1 (suppress tab) and BROWSER_CHANNEL=msedge for Playwright if Chrome is missing. No dotenv autoload.
- A missing model calls for train_models.bat. Missing UI calls for scripts\build.bat install. A repeat launch reopens a healthy FasalRakshak server. If another service occupies 8000, use the address printed in the console (up to 8009). Stop the original server before switching project copies. If weather fails, enter a manual observation. For pip resolution problems use the venv Python with -m pip install --upgrade pip and rerun setup.
- Back up data/farms.db with the server stopped. Keep data/admin.key private. Anyone with local workspace access can view farms. Use one trusted PC. Never bind to a public interface.
- A source-only checkout requires the CSVs again. Do not copy the venv between computers.

## Before publishing changes

Check the output of these commands locally. Git should show no tracked files matching the ignore rules. Keep CSVs, database dumps, connection templates with project details, local credentials and prepared team archives out of commits. Only the blank .env.example template belongs in version control.

~~~powershell
git status --short
git ls-files --cached --ignored --exclude-standard
git diff --cached --stat
git diff --cached --check
~~~

## Team demo ZIP

For the prepared Windows archive, use READ ME FIRST.txt and FIRST_RUN.bat instead of the developer setup. Python 3.11 x64 and internet for pip are sufficient with the included dist and model. Subsequent launches use start.bat. Only the four original CSVs belong under data/raw in this archive. Do not include private keys, local records, reference documents or dependency directories.

## Weather and station setup

See [Farm location and provider keys](CONDITIONS.md). An upgraded source checkout needs the current backend dependencies including reverse-geocode, a rebuilt frontend and a fresh start.bat process. FIRST_RUN.bat installs the correct runtime for the team ZIP. CONNECT_STATIONS.bat is optional.
