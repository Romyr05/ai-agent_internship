create table public.message (
    job_id      uuid primary key,
    platform    text not null,
    topic       text not null,
    caption     text not null,
    image_url   text not null,
    status      text not null
                check (status in ('pending', 'approved', 'rejected', 'posted', 'failed', 'expired')),
    feedback    text,
    campaign    text not null,
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now()
);

alter table public.message enable row level security;
