# Supabase PostgreSQL for FasalRakshak

## Daily use

Run **start.bat** in the connected folder. Open the address printed in its window and check that the sidebar footer reads **PostgreSQL workspace**. The health response at `/api/health` includes the database type. Older windows can still point at SQLite. Close obsolete app tabs and stop any unused launcher with Ctrl+C in its own console.

In the Supabase dashboard, open Table Editor and switch the schema selector from **public** to **fasalrakshak**. The tables are farms, cycles, entries and settings. The React client uses local FastAPI. The model, training CSVs and local administrator key remain on the PC.

An online connection is required for PostgreSQL. For an offline demonstration, double-click **START_OFFLINE.bat** and confirm **SQLite workspace**. The two databases are independent. Writes do not synchronize. Do not use the offline copy as an up-to-date backup after cloud edits.

## First connection on a trusted Windows PC

1. Install the application with FIRST_RUN.bat or setup.bat. Stop the temporary SQLite server.
2. Use an authorized Supabase project. This application needs PostgreSQL only. The Data API can stay disabled.
3. In [Connect](https://supabase.com/docs/guides/database/connecting-to-postgres), select Direct, then **Session pooler** and URI. Copy the unedited template containing the password placeholder. Use port 5432. The exact host comes from the project.
4. Run **CONNECT_SUPABASE.bat**. Paste the template into the hidden prompt, press Enter and enter the original database password separately. On a PC with a prefilled `data/supabase.uri` template only the masked password dialog appears. Never put a real password into that file. Do not share the owner password, connection strings, admin key or encrypted credential.
5. The script creates the private schema if absent and grants one generated login access to this workspace. It validates read and write access, rolls back the test write and activates the encrypted credential. Run start.bat. Running CONNECT_SUPABASE.bat again checks the saved login.

The owner password is used for provisioning only. Setup stores a separate login protected by Windows DPAPI under `data/supabase.bin`. A pending setup uses `data/supabase.pending`. Use the same Windows account to resume. Failed verification does not overwrite an active credential. An explicitly configured FASAL_DB takes precedence, including in automated tests. No browser-side Supabase key is required.

## Data and access boundaries

The desktop schema represents one shared workspace. Every connected installation can access the same farms, coordinates, crop cycles and settings. Desktop installations have no farmer-level authentication. The app remains bound to 127.0.0.1. Do not expose this backend publicly. Each installation uses its own local admin key. Sharing a clean ZIP does not grant access to the live project.

The restricted login belongs to the fasal_workspace group. Row-level security policies authorize this group for the shared workspace. Grants permit farm creation and profile updates, append-only cycles and entries, and settings management. The app has no schema creation permission. New trusted installations require separate provisioning. Keep private data and credentials out of shared archives. To retire a login, a project owner can disable that installation's generated fasal_ role in Supabase. Do not revoke the group used by the other installations.

The backend uses SQLAlchemy and psycopg over [verified TLS](https://supabase.com/docs/guides/platform/ssl-enforcement). The bundled [public Supabase root certificate](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt) comes from Database Settings. If the CA rotates, replace it from the official dashboard. Do not turn off verification. The per-process connection pool permits two persistent connections plus one overflow connection.

## One-time SQLite copy

Only use this for an **empty** PostgreSQL workspace after the owner authorizes the transfer of all local data. Stop writes on both sides. From the project directory run the preview, then the import if the counts are correct.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.copy_sqlite
.\.venv\Scripts\python.exe -m scripts.copy_sqlite --copy
~~~

The importer reads data/farms.db in read-only mode, remaps IDs, preserves ranking and cycle links and compares rows before commit. A nonempty destination is refused. This is a one-time copy. Further changes to either database stay in that database.

## Maintenance

The initial schema is in `supabase/migrations/20261215101855_private_farm_workspace.sql`. The setup script executes it as a transaction when the schema is absent. It does not register migration history with the CLI. Baseline this version before adopting db push on a provisioned project. Do not re-run the initial SQL against populated tables. The dashboard role and schema selector may display the tables separately from public.

If the project is paused, resume it in the dashboard and restart the launcher. Verify that the Session pooler and password belong to the same project. A connection error never silently switches a configured workspace to SQLite.

## Render workspace

The hosted app uses the same project with a separate schema, `fasalrakshak_live`. Select that schema in Table Editor for live records. The desktop schema stays private. There is no synchronization between them.

For a fresh installation, apply `supabase/migrations/20261215160000_live_farm_workspace.sql` and then `supabase/migrations/20261216090000_live_farm_ownership.sql` once as the project owner. Create a dedicated login with a random name starting with `fasal_live_` and a strong unique password. Grant it membership only in `fasal_live_workspace`. Use the Supabase session pooler URI with that login and project suffix, port 5432, database `postgres` and no query parameters. Save it only as the Render backend secret `FASAL_LIVE_DB`. Never use the owner or desktop credentials. The backend verifies TLS using the bundled CA.

On deployment, check the authenticated `/api/health` response for PostgreSQL and compare farm IDs and profiles with the previous deployment. The hosted process refuses to start if the connection fails or the login can access the desktop schema. Keep the same secret on subsequent deployments. Only saved records persist. Back up the live schema separately before destructive changes.

### Personal accounts

Enable email/password sign-ups in Supabase Authentication. Set the project's modern publishable key as SUPABASE_PUBLISHABLE_KEY on Render. The server derives the project URL from the pooler username. Never use a service role or secret key. The demo can use instant registration by disabling Confirm email in Sign In / Providers. This setting is project-wide. Users can register addresses they do not own. For verified accounts configure SMTP, site URL and confirmation redirects before enabling confirmation.

Supabase Auth manages personal passwords. The client stores sessions per browser tab, refreshes access tokens and signs out from the sidebar. FastAPI validates bearer tokens with the project's Auth user endpoint and sets the returned UUID on each PostgreSQL transaction. Restrictive policies filter farms by owner and restrict cycles and entries through the parent farm. Missing identity grants no farm access. Existing NULL owners belong exclusively to the shared demo, which uses a temporary server session lasting at most eight hours or until process restart. Never roll back by removing ownership policies.

Administration retains a separate key for site-wide settings and reference data. It does not grant access to other accounts' farms. The ownership foreign key prevents deleting a user with farms until their records are explicitly handled.
