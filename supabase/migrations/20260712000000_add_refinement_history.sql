-- drafting turns (last 10) captured at submit time; null on rows not
-- created by POST /submit (agent.py rows, all pre-existing rows)
alter table public.message
    add column refinement_history jsonb;
