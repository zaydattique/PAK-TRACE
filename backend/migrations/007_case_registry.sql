create table if not exists case_registry (
    case_id uuid primary key,
    case_number text not null unique,
    owner_city text not null check (owner_city in ('lahore','karachi','islamabad')),
    registered_by bigint,
    registered_at timestamptz not null default now()
);
create index if not exists case_registry_owner_idx on case_registry(owner_city, registered_at desc);

insert into case_registry(case_id, case_number, owner_city, registered_by, registered_at)
select id, case_number, city, created_by, created_at
from cases
on conflict(case_id) do update
set case_number=excluded.case_number,
    owner_city=excluded.owner_city,
    registered_by=excluded.registered_by,
    registered_at=excluded.registered_at;
