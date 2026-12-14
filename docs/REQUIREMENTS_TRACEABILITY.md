# Report traceability

Report tables 4.1 and 4.2. All views are in frontend/main.tsx. Routes and persisted schemas are in backend/main.py. Tests below refer to backend/tests/test_app.py and scripts/browser_check.py. Paths omit /api.

| Requirement | Implementation and endpoints | Evidence | Status |
|---|---|---|---|
| FR-1 | forms.tsx, Profile, /farms, /farms/{fid}, /cycles under farm | test_farms, test_isolation, test_reopen_database | Implemented |
| FR-2 | Profile.pair, recommend checks, observation empty states | test_plan, test_monitor, test_isolation | Implemented |
| FR-3 | ml/train.py, /farms/{fid}/recommend, ranking history | test_plan, reports/model.json, browser ranking | Partial seasonal fit unavailable |
| FR-4 | field.calendar, /farms/{fid}, /cycles/{cid}/tasks | test_calendar, browser completion | Partial IR64 and manual reminders |
| FR-5 | /cycles/{cid}/notes, /manual, /weather, /history | test_monitor, test_cache_and_location, browser note | Implemented manual observations, optional satellite absent |
| FR-6 | field.assess, alerts in GET /farms/{fid} | test_risk, test_cache_and_location | Limited to rainfall and reported standing water |
| FR-7 | field.assess action and guide, same GET | test_risk, browser Act | Implemented within screened issues, expert review pending |
| FR-8 | calculate, /cycles/{cid}/estimates, download | test_finance, browser report | Scenario calculator verified, no yield ML |
| FR-9 | result cards, timestamps, benchmark, costs and export | browser_check, DEMO.md | Implemented, user study pending |
| FR-10 | /admin, /admin/config, /admin/references, ml/audit.py | test_admin, browser matrix | Metadata CRUD and configuration. Raw replacement and retraining use local files and scripts. |

The quality table has no numeric IDs. Plain language and transparency are reviewed through screenshots and demonstration. Safety uses published references in DECISIONS.md, with field validation outstanding. Modularity is exercised by calendar and finance tests. Integrity is evidenced by reports/inventory.json and source hashes. Reproducibility uses pinned packages, saved metrics and seed 42. Maintenance uses local Git, AGENTS.md and STATUS.md.

Chapter 4 equations are alternatives. Ranking uses a fitted classifier, the calendar uses reference offsets and risks use a threshold. Revenue and net follow equation 4.4. Chapter 5 uses four logical layers as documented in ARCHITECTURE.md.
