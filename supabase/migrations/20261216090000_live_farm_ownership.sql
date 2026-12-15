-- Browser users never connect to this schema. FastAPI sets the verified
-- Supabase user UUID (or "demo") for the lifetime of each transaction.
alter table fasalrakshak_live.farms add column owner_id uuid references auth.users(id);
-- Existing shared farms keep a NULL owner. No user can claim them.
alter table fasalrakshak_live.farms alter column owner_id set default
    nullif(nullif(current_setting('fasal.actor', true), ''), 'demo')::uuid;
create index farms_owner_id_idx on fasalrakshak_live.farms (owner_id, id);

-- Keep existing backend grants and narrow every permitted operation. Without
-- an actor, both NULL and empty settings deny all rows, even after pool reuse.
create policy owned_farms on fasalrakshak_live.farms as restrictive
    to fasal_live_workspace using (
        owner_id = (select nullif(nullif(current_setting('fasal.actor', true), ''), 'demo')::uuid)
        or (owner_id is null and (select current_setting('fasal.actor', true)) = 'demo')
    );

create policy owned_cycles on fasalrakshak_live.cycles as restrictive
    to fasal_live_workspace using (
        farm in (select id from fasalrakshak_live.farms)
    );

-- USING also supplies WITH CHECK for ALL policies unless overridden.
create policy owned_entries on fasalrakshak_live.entries as restrictive
    to fasal_live_workspace using (
        farm in (select id from fasalrakshak_live.farms)
    ) with check (
        farm in (select id from fasalrakshak_live.farms)
        and (cycle is null or exists (
            select 1 from fasalrakshak_live.cycles c
            where c.id = entries.cycle and c.farm = entries.farm
        ))
    );
