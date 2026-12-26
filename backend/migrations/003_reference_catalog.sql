create table if not exists reference_catalog (
    code text primary key,
    label text not null,
    category text not null,
    active boolean not null default true,
    updated_at timestamptz not null default now()
);
create index if not exists reference_catalog_category_idx on reference_catalog(category, active);
