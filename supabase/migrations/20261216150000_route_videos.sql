-- Videos on a Route's nodes: the whole course (`route`), a group or a topic. The file lives in
-- the `files` bucket and the `files` table, like any other upload; this links it to the node with
-- its order and its duration. Safe to run more than once.

create table if not exists route_videos (
  id bigserial primary key,
  node_id bigint not null references nodes(id) on delete cascade,
  file_id bigint not null unique references files(id) on delete cascade,
  title text,
  duration_seconds double precision,
  position integer not null default 0,
  created_at timestamptz not null default now()
);

create index if not exists route_videos_node_id_idx on route_videos (node_id, position, id);

-- RLS on, with no public policies: only the backend (service role) gets in.
alter table route_videos enable row level security;
