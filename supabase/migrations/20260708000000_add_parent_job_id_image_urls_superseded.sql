alter table public.message
    add column parent_job_id uuid,
    add column image_urls    jsonb;

alter table public.message
    drop constraint message_status_check;

alter table public.message
    add constraint message_status_check
    check (status in ('pending','approved','rejected','posted','failed','expired','superseded'));
