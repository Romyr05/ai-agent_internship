alter table message add column batch_id uuid;
alter table message add column batch_seq int;
alter table message add column batch_name text;
alter table message add column with_link boolean not null default true;
create index message_batch_id_idx on message (batch_id);
