-- topic is a legacy agent.py field; rows created by POST /submit omit it
alter table public.message
    alter column topic drop not null;
