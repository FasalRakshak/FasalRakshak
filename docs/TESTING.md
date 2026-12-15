# Verification record

14 December 2026, Windows x64, Python 3.11, local Chrome. Run .\run_tests.bat from D:\FasalRakshak. It runs pytest, TypeScript checking, Vite production build and scripts/browser_check.py against an isolated temporary database. The test browser blocks requests outside its loopback origin. Run .\.venv\Scripts\python.exe -m pytest -q for API tests only.

| Test | Expected and observed | Result |
|---|---|---|
| test_farms | Health reachable, bad area, pH, missing inputs and incomplete coordinates rejected, edited farm readable | Pass |
| test_plan | Load model, rice first, invalid crop and out-of-range rain rejected, cycle readable | Pass |
| test_calendar | June 1 + 45 days starts reproductive stage and +110 reaches September 19, jute has no reference | Pass |
| test_monitor | Missing coordinates 422, simulated timeout 503, manual reading, note and task saved, 36 historical subdivisions | Pass |
| test_risk | Missing weather message, 64.4 below, 64.5 and 204.5 trigger, standing water adds review, drainage option present | Pass |
| test_finance | 2 ha × 3 t/ha = 6000 kg, ₹20/kg yields ₹120000, ₹50000 expenses give ₹70000 net and 140% ROI. Zero denominators, loss, negative input, acres and quintals checked | Pass |
| test_admin | Unauthorized access refused, settings change, reference create, update, removal and loaded model confirmed | Pass |
| test_cache_and_location | Two requests use one mocked fetch, location change excludes previous forecast | Pass |
| test_isolation | Cross-farm ranking, cross-site write, missing N and invalid manual weather rejected | Pass |
| test_reopen_database | Independent interpreter reads saved cycle and ranking | Pass |

Final batch output recorded 10 passed in 4.78 seconds. No test warnings. Production build succeeded. Chrome at 1440 × 930 exercised example creation, editing, ranking, selection, completion, manual weather, notes, archive, risks, guidance, calculation, download contents, reload and admin. At 390 × 930 it reviewed saved results, navigation, matrix and note entry. No detected document overflow, page exceptions or console errors. Screenshots in ignored reference folder. Physical phone and farmer usability studies remain untested.

Also passed setup.bat in the prepared environment, train_models.bat and independent evaluation, pip check, start.bat with browser opening suppressed, root HTTP 200, health and schema. Live Open-Meteo smoke returned five dates for Pune coordinates. No guarantee of provider availability. SHA-256 matched all four original CSVs and report. No fresh-machine install or public deployment tested.
Launcher regression test uses isolated ports to verify fallback and a second launch. Full backend run passed 11 tests. Also verified start.bat with a running instance on 8000 and browser opening suppressed.

## Glass interface regression, 15 December 2026

run_tests.bat passed 11 backend tests, TypeScript checking, Vite production build and Chrome checks at 1440 and 390 px. The browser runner uses a temporary SQLite database and blocks external traffic. It visits Overview, Farms, Plan, Manage, Monitor, Predict, Act, Assess, Reports and Administration at both widths, including the unlocked model dashboard. Screenshots are in the ignored reference folder. The overview also passed header and page-width checks at 320, 680, 768, 901, 1024 and 1280 px.

Additional checks cover expense pinning, keyboard rainfall selection, closing the alert dialog with Escape, mobile menu dismissal, temporary reference cancellation and confirmed removal, and report download. Screenshot inspection found narrow selectors, long-page background seams and a wrapped tablet wordmark. All three were corrected and the suite rerun. Physical phones, assistive technology certification and other browser engines remain untested. Live weather was not called during this offline regression.

## Liquid Glass review, 15 December 2026

The final run_tests.bat run passed 11 backend tests, TypeScript checking, Vite production build and both Chrome workflows. Captured and inspected the ten screens at 1440 and 390 px with example data. Verified the overview at 320, 680, 768, 901, 1024 and 1280 px as well. Checked scrolled pages, menus, alert and admin dialogs, keyboard chart selection, reduced motion, offline use and export. The first refinement introduced a 680 px overflow from the heading shadow. The final regression passed after constraining the shadow. These are Chrome viewport tests, not hardware or frame-rate measurements. External services and physical mobile devices were not tested in this UI pass.

## Sunset farm glass review, 15 December 2026

The production build and 11 backend tests passed. The isolated Chrome walkthrough covered all ten pages at 1440 and 390 px. It verifies decoding of the sunset image, the computed 25 px backdrop blur on the header, weather card, metric and article, and navigation from saved weather to Monitor. The overview was also checked at 320, 680, 768, 901, 1024 and 1280 px. Screenshot review led to softer heading shadows, more legible header controls and a portrait crop that shows the tree trunk. Mobile checks use simulated viewports. Physical devices and live forecasts were outside this UI test.

## Navigation and scroll review, 15 December 2026

Chrome tests now allow native scrollbar rendering so the app must hide tracks itself. The run passed all 11 backend tests, the production build and desktop and mobile workflows. Checks cover single-line labels, sidebar overflow, hidden tracks, wheel scrolling at 1280 by 560 and arrow-key scrolling in the confusion matrix. Inspected desktop screenshots at 1440 and 1061 px and the open menu at 390 px.

## PostgreSQL verification, 15 December 2026

The normal run_tests.bat passed 13 tests, the production build and Chrome at 1440 and 390 px using isolated SQLite. Credential tests cover the session pooler URI, host restrictions, DPAPI round trip and failure on unreadable credentials. A disposable PostgreSQL 16 cluster passed the ten application tests with an isolated test database. Verified a second restricted login, import equality and refusal of duplicates. The CLI security advisor ran on the disposable instance with simulated Supabase client roles.

On the hosted PostgreSQL 17 project, verified TLS, RLS and lack of client SELECT privileges on each table. Checked that the runtime login cannot create databases or roles and does not bypass RLS. Verified a rolled-back settings write and compared the approved imported records with the original snapshot after reconnecting. Read-only browser checks opened Plan, Manage, Monitor, Predict, Act, Assess and Reports on the connected backend. Tests do not automatically run against hosted data.

## Location and conditions, 15 December 2026

The 20 backend tests, TypeScript check, production build and both compiled Chrome workflows passed. Location and air tests cover opt-in and refusal, city matching, cached previews, forced refresh, the administrator switch, manual priority, location changes, archived cycles, concurrent edits, invalid or stale provider data, and protected key storage. Chrome simulated denied and allowed location permission, retained the opt-in after reload, advanced the clock 16 minutes, checked that automatic refresh preserved a manual reading and verified that copying climate data left representative rainfall alone. Checked the rendered farm and station controls at mobile width. These were simulated viewports and locations.

A separate live sample with a temporary database returned five forecast days, an Open-Meteo air estimate and a nearby OpenAQ observation for the example Pune coordinates. Verified a repeated automatic request reused the saved forecast. On the configured PostgreSQL workspace, verified the farm row lock in a rolled-back transaction and checked the new server's health and schema. No hosted farm updates were required. After provider verification, a second live test on the example coordinates returned weather, the air estimate, OpenAQ and direct CPCB observations together. The government API returned avg_value as its field ID and pollutant_avg as the display name. The adapter accepts both. Regression tests exercise application and JSON headers and a station response using the live field ID.

The compiled dashboard displayed both live feeds and the five-day forecast in a temporary Chrome workspace using example coordinates. Checked widths 1440, 960, 768, 390 and 320 px for both page and air panel overflow. A full-width forecast and air panel in Overview avoids stretching the adjacent recommendation card. Both isolated workflow runs passed again after the layout change.

## Source checkout verification, 15 December 2026

Exported the Git index to a fresh temporary directory. Verified that Windows launchers checked out with CRLF and that no data, installed environment or built UI was present. With no training CSV, setup.bat created data/raw, reported the missing input and exited. After supplying the four original CSVs, setup.bat installed the dependencies, built the interface, trained the model and returned success. All 20 backend tests passed in that environment. The ignore checks covered 26 private or generated paths and nine intended source files. No tracked files matched the final ignore rules.

For the hosted isolation test, install pgserver==0.1.4 in a development environment and run `python -m scripts.check_accounts`. This creates a temporary PostgreSQL cluster with two simulated Supabase users and a demo session. It tests ownership, hidden records, session expiry on logout, invalid tokens and administrator protection. Run the normal run_tests.bat for the existing desktop workflow.

Run `python -m backend.datasets` to verify all four unmodified CSVs and detect unexpected files in the distribution directory. The API and Chrome checks require four Match entries. District tests cover same-state matching, accented names, a county distinct from the nearest town and ambiguous divisions.
