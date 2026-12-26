create table if not exists concurrency_lab (
    id uuid primary key,
    value integer not null default 0,
    created_at timestamptz not null default now()
);
