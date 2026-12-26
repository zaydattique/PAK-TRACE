import os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"backend"))
from app.config import settings
from app.db import connection
from app.security import hash_password

SCHEMA = """
create extension if not exists pgcrypto;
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
"""
email=os.getenv("DEFAULT_ADMIN_EMAIL","admin@paktrace.local")
password=os.getenv("DEFAULT_ADMIN_PASSWORD","")
if len(password)<14: raise SystemExit("Set DEFAULT_ADMIN_PASSWORD to at least 14 characters before bootstrap")
for city,url in settings.databases.items():
    with connection(city) as conn:
        conn.execute(SCHEMA)
        conn.execute("insert into app_users(name,email,password_hash,role) values(%s,%s,%s,'admin') on conflict(email) do nothing",("System Administrator",email,hash_password(password)))
        print(f"{city}: schema ready")
