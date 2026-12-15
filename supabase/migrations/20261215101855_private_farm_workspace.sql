do $workspace$
begin
    -- Single shared workspace, accessed only through FastAPI.
    create schema fasalrakshak;
    revoke all on schema fasalrakshak from public;
    create role fasal_workspace nologin;
    grant usage on schema fasalrakshak to fasal_workspace;

    create table fasalrakshak.farms (
        id integer generated always as identity primary key,
        profile jsonb not null
    );
    create table fasalrakshak.cycles (
        id integer generated always as identity primary key,
        farm integer not null references fasalrakshak.farms(id),
        plan jsonb not null
    );
    create table fasalrakshak.entries (
        id integer generated always as identity primary key,
        farm integer not null references fasalrakshak.farms(id),
        cycle integer references fasalrakshak.cycles(id),
        kind text not null,
        stamp text not null,
        data jsonb not null
    );
    create table fasalrakshak.settings (
        key text primary key,
        value jsonb not null
    );
    create index cycles_farm_id on fasalrakshak.cycles (farm, id desc);
    create index entries_farm_id on fasalrakshak.entries (farm, id desc);
    create index entries_cycle_kind_id on fasalrakshak.entries (cycle, kind, id desc);

    revoke all on all tables in schema fasalrakshak from public;
    grant select, insert on fasalrakshak.farms, fasalrakshak.cycles,
        fasalrakshak.entries to fasal_workspace;
    grant update (profile) on fasalrakshak.farms to fasal_workspace;
    grant select, insert, update, delete on fasalrakshak.settings to fasal_workspace;

    -- Only the backend group shares the workspace. No client-facing policies.
    alter table fasalrakshak.farms enable row level security;
    alter table fasalrakshak.cycles enable row level security;
    alter table fasalrakshak.entries enable row level security;
    alter table fasalrakshak.settings enable row level security;
    create policy backend_farms on fasalrakshak.farms
        to fasal_workspace using (true) with check (true);
    create policy backend_cycles on fasalrakshak.cycles
        to fasal_workspace using (true) with check (true);
    create policy backend_entries on fasalrakshak.entries
        to fasal_workspace using (true) with check (true);
    create policy backend_settings on fasalrakshak.settings
        to fasal_workspace using (true) with check (true);
end;
$workspace$;
