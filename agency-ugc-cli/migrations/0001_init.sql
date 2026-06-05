-- Agency UGC CLI — minimal schema.
-- Apply in the Supabase SQL editor, or with: agency init-db --print | psql "$DATABASE_URL"

create table if not exists brands (
    id   uuid primary key default gen_random_uuid(),
    name text unique not null
);

create table if not exists generations (
    id            uuid primary key default gen_random_uuid(),
    brand         text not null,
    product       text not null,
    prompt        text not null,
    arcads_job_id text,
    video_url     text,
    cost_usd      numeric(10, 2) not null default 0,
    status        text not null default 'pending',
    created_at    timestamptz not null default now()
);

-- status: pending | rendering | rendered | failed | approved | rejected
create index if not exists generations_status_idx on generations (status);
create index if not exists generations_created_idx on generations (created_at desc);
