# Handover

**Phase 9, 14 Dec 2026 22:36 IST.** Local demonstration ready. Last engineering checkpoint e11bdf3. Final documentation checkpoint is the handover commit at HEAD. Started 14 Dec 22:08:52 IST, deadline 16 Dec 10:08:52 IST, approximately 35 h 33 min remaining at this update.

Last completed work verified 10 backend tests, TypeScript and Vite, isolated Chrome at 1440 and 390 px, separate-process SQLite retrieval, local start and saved-model evaluation. All six stages use real local data or user assumptions. Random Forest test accuracy 438/440. See TESTING.md and BUGS.md.

No blocker for the local walkthrough. Field claims remain blocked by unverified benchmark units, absent season labels, derived yield fields and lack of expert validation. Only IR64 rice has a reference timeline. No farmer account separation. Local private data, model, venv and frontend build are ignored by Git. Do not discard this directory.

Next immediate action is rehearsal with DEMO.md. Use the already running home page if reachable. For a new session read ROADMAP.md and REQUIREMENTS_TRACEABILITY.md, inspect Git and run the following from PowerShell as needed.

~~~powershell
Set-Location D:\FasalRakshak
git status --short
git log -1 --oneline
.\run_tests.bat
.\start.bat
~~~

Open http://127.0.0.1:8000. Use a second terminal for Invoke-RestMethod http://127.0.0.1:8000/api/health. Stop with Ctrl+C. For a new installation follow SETUP.md. Do not retrain on startup. Prioritize regional review and licensed field validation for a future version.
Team distribution added after handover. Use FIRST_RUN.bat for the built Windows ZIP and setup.bat for source development. See docs/SETUP.md.
Launcher update verified against the running server. Repeated starts reuse the existing app. An unrelated busy port triggers fallback. All 11 backend tests passed.
15 Dec 2026. UI refresh complete after c1d4155. See DESIGN_SYSTEM.md. All ten screens verified on Chrome at desktop and mobile widths, 11 backend tests and the production build passed. Run .\run_tests.bat to repeat. Refresh any previously open tab to load the new assets.
15 December 2026. Liquid Glass redesign verified on all pages at desktop and mobile Chrome widths. Previous checkpoint 0022ba7. See DESIGN_SYSTEM.md and TESTING.md. Refresh an existing tab to load the new assets. No backend, model, API or database changes.

15 December 2026. Sunset farm refresh completed after checkpoint 3dbc904. Shared 25 px backdrop blur, pill actions and responsive weather metrics are documented in DESIGN_SYSTEM.md. The build, 11 backend tests and both Chrome workflows passed. Start the app with start.bat or reload an open tab. Use the printed local URL when multiple copies are running.

15 December 2026. Supabase integration verified after checkpoint 4fc1656. Use start.bat and check for PostgreSQL workspace. START_OFFLINE.bat opens the independent SQLite copy. See SUPABASE.md. No synchronization or public deployment.

15 December 2026. [Location and automatic conditions](CONDITIONS.md) are available after checkpoint 58e9a0c. Existing farm settings remain off until saved with consent. Open-Meteo, OpenAQ and the direct data.gov.in CPCB feed returned live readings for the sample site. Each Windows installation needs its own private station keys. All 20 tests, build and compiled Chrome runs passed. Launch start.bat and use the printed address.

15 December 2026. GitHub preparation follows 76676a0. For a clone, follow README.md and obtain the four CSVs privately. Source setup rebuilds the UI and trains the model. The checked-in .env.example documents optional process variables. Keep credentials and team archives on the local computer.

Render demo preparation includes the approved model snapshot, annual rainfall archive, a password gate, and an isolated persistent Supabase workspace in fasalrakshak_live. Windows and Supabase launchers remain separate. See README.md.

16 December 2026. The Render entry point supports individual Supabase Auth accounts and a separate shared demo. Desktop and offline behavior stays single-workspace. See SUPABASE.md for configuration and deployment checks.

16 December 2026. Git and the Render build include exactly four audited CSVs in data/raw. Follow DATASET_LICENSES.md for credits and restrictions. The four files supersede older manual copy instructions. The live farm form can use location permission to suggest state and district. Manual corrections remain available.

16 December 2026. Assess now prefills historical yield for supported crop and district pairs. Saved scenarios take priority. See DATASETS.md for the time holdout and limitations.
