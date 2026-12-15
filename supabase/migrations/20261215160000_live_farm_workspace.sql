do $workspace$
begin
    -- Isolated hosted workspace, accessed only through FastAPI.
    create schema fasalrakshak_live;
    revoke all on schema fasalrakshak_live from public;
    create role fasal_live_workspace nologin;
    grant usage on schema fasalrakshak_live to fasal_live_workspace;

    create table fasalrakshak_live.farms (
        id integer generated always as identity primary key,
        profile jsonb not null
    );
    create table fasalrakshak_live.cycles (
        id integer generated always as identity primary key,
        farm integer not null references fasalrakshak_live.farms(id),
        plan jsonb not null
    );
    create table fasalrakshak_live.entries (
        id integer generated always as identity primary key,
        farm integer not null references fasalrakshak_live.farms(id),
        cycle integer references fasalrakshak_live.cycles(id),
        kind text not null,
        stamp text not null,
        data jsonb not null
    );
    create table fasalrakshak_live.settings (
        key text primary key,
        value jsonb not null
    );
    create index cycles_farm_id on fasalrakshak_live.cycles (farm, id desc);
    create index entries_farm_id on fasalrakshak_live.entries (farm, id desc);
    create index entries_cycle_kind_id on fasalrakshak_live.entries (cycle, kind, id desc);

    revoke all on all tables in schema fasalrakshak_live from public;
    grant select, insert on fasalrakshak_live.farms, fasalrakshak_live.cycles,
        fasalrakshak_live.entries to fasal_live_workspace;
    grant update (profile) on fasalrakshak_live.farms to fasal_live_workspace;
    grant select, insert, update, delete on fasalrakshak_live.settings to fasal_live_workspace;

    -- Only the backend group shares the workspace. No client-facing policies.
    alter table fasalrakshak_live.farms enable row level security;
    alter table fasalrakshak_live.cycles enable row level security;
    alter table fasalrakshak_live.entries enable row level security;
    alter table fasalrakshak_live.settings enable row level security;
    create policy backend_farms on fasalrakshak_live.farms
        to fasal_live_workspace using (true) with check (true);
    create policy backend_cycles on fasalrakshak_live.cycles
        to fasal_live_workspace using (true) with check (true);
    create policy backend_entries on fasalrakshak_live.entries
        to fasal_live_workspace using (true) with check (true);
    create policy backend_settings on fasalrakshak_live.settings
        to fasal_live_workspace using (true) with check (true);
end;
$workspace$;
