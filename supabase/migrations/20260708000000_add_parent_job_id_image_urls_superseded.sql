-- 1. new columns
alter table public.message
    add column parent_job_id uuid,
    add column image_urls    jsonb;

-- 2. backfill existing rows before making image_urls required
update public.message
    set image_urls = json_build_array(image_url)
    where image_urls is null;

-- 3. enforce not null now that every row has a value
alter table public.message
    alter column image_urls set not null;

-- 4. drop the old single-image column
alter table public.message
    drop column image_url;

-- 5. add superseded to the status constraint
alter table public.message
    drop constraint message_status_check;

alter table public.message
    add constraint message_status_check
    check (status in ('pending','approved','rejected','posted','failed','expired','superseded'));
