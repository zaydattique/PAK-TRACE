create table if not exists case_assignments (
    id uuid primary key,
    case_id uuid not null references cases(id) on delete cascade,
    assignee_name text not null,
    assignee_email text not null,
    assigned_by_name text not null,
    assigned_by_email text not null,
    status text not null default 'active' check (status in ('active','completed')),
    notes text not null default '',
    created_at timestamptz not null default now(),
    completed_at timestamptz
);
create index if not exists case_assignments_case_idx on case_assignments(case_id, created_at desc);
create index if not exists case_assignments_assignee_idx on case_assignments(lower(assignee_email), status);
