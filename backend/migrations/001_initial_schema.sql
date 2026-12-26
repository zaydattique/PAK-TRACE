
create table if not exists app_users (
 id bigserial primary key, name text not null, email text not null unique,
 password_hash text not null, role text not null check(role in ('admin','investigator','reviewer')),
 active boolean not null default true, created_at timestamptz not null default now()
);
create table if not exists cases (
 id uuid primary key, case_number text not null unique, title text not null,
 city text not null check(city in ('lahore','karachi','islamabad')),
 category text not null default 'General', priority text not null check(priority in ('low','medium','high','critical')),
 status text not null default 'open' check(status in ('open','investigating','pending','closed','archived')),
 summary text not null default '', created_by bigint references app_users(id),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index if not exists cases_created_idx on cases(created_at desc);
create index if not exists cases_status_idx on cases(status);
create table if not exists case_people (
 id uuid primary key, case_id uuid not null references cases(id) on delete cascade,
 full_name text not null, relationship text not null check(relationship in ('suspect','witness','victim','other')),
 phone text not null default '', details text not null default '', created_by bigint references app_users(id),
 created_at timestamptz not null default now()
);
create table if not exists evidence (
 id uuid primary key, case_id uuid not null references cases(id) on delete cascade,
 title text not null, evidence_type text not null, reference_code text not null unique,
 description text not null default '', created_by bigint references app_users(id),
 created_at timestamptz not null default now()
);
create table if not exists custody_events (
 id bigserial primary key, evidence_id uuid not null references evidence(id) on delete cascade,
 action text not null, handler_name text not null, notes text not null default '',
 actor_id bigint references app_users(id), created_at timestamptz not null default now()
);
create table if not exists case_notes (
 id uuid primary key, case_id uuid not null references cases(id) on delete cascade,
 body text not null, author_id bigint references app_users(id), author_name text not null,
 created_at timestamptz not null default now()
);
create table if not exists distributed_records (gid text primary key, label text not null, value text not null, coordinator text not null, created_by bigint, created_at timestamptz not null default now());
create table if not exists audit_events (
 id bigserial primary key, actor_id bigint, actor_name text not null, action text not null,
 entity_type text not null, entity_id text not null, detail text not null default '',
 created_at timestamptz not null default now()
);
create index if not exists audit_created_idx on audit_events(created_at desc);
create table if not exists distributed_transactions (
    gid text primary key,
    coordinator text not null check (coordinator in ('lahore','karachi','islamabad')),
    participants jsonb not null,
    decision text not null check (decision in ('preparing','commit','rollback')),
    state text not null check (state in ('preparing','in_doubt','committed','rolled_back')),
    created_by bigint,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists distributed_transactions_state_idx
    on distributed_transactions(state, updated_at desc);
create table if not exists evidence_custody_events (
    id bigserial primary key,
    evidence_id uuid not null references evidence(id) on delete restrict,
    from_handler text,
    to_handler text not null,
    action text not null check (action in ('registered','transferred','returned','released')),
    notes text not null default '',
    actor_id bigint references app_users(id),
    created_at timestamptz not null default now()
);
create index if not exists evidence_custody_history_idx
    on evidence_custody_events(evidence_id, created_at, id);

