-- 1. new columns for messages
alter table public.message
    add column caption_body text,
    add column utm_link     text;

-- 2. backfill: caption_body = caption with the historical link (campaign in
--    its original casing — the only string that appears in the caption)
--    replaced by the {{LINK}} placeholder; utm_link = new all-lowercase link.
--    Rows where the link doesn't match keep the full caption, token-less.
update public.message m
set caption_body = replace(m.caption, x.old_link, '{{LINK}}'),
    utm_link     = x.new_link
from (
    select job_id,
           'https://www.worldwideshippingandlogistics.com/?utm_source=' || lower(platform)
               || '&utm_medium=social&utm_campaign=' || campaign        as old_link,
           'https://www.worldwideshippingandlogistics.com/?utm_source=' || lower(platform)
               || '&utm_medium=social&utm_campaign=' || lower(campaign) as new_link
    from public.message
) x
where m.job_id = x.job_id;

-- 3. rebuild the stored caption from body + lowercase link, only where the
--    placeholder actually landed
update public.message
set caption = replace(caption_body, '{{LINK}}', utm_link)
where caption_body like '%{{LINK}}%';
