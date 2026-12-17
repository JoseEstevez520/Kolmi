-- Explore's prediction log: what each view offered (concepts, related cards, ghosts) and what
-- the person clicked. One row per offered item, updated when clicked; a click that was not
-- offered is stored as its own row. Deleted with its session or person. Safe to run twice.
create table if not exists explore_clicks (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  session_id uuid not null references explore_sessions(id) on delete cascade,
  view_id uuid not null references explore_views(id) on delete cascade,
  offered_key text not null,
  offered_kind text not null default 'concept',
  offered_label text not null default '',
  rank integer not null default 0,
  score double precision,
  reason text not null default '',
  source text not null default 'predictor',
  clicked boolean not null default false,
  clicked_at timestamptz,
  created_at timestamptz not null default now(),
  unique (view_id, offered_key)
);

create index if not exists explore_clicks_user_id_idx on explore_clicks (user_id, created_at desc);
create index if not exists explore_clicks_session_id_idx on explore_clicks (session_id);
create index if not exists explore_clicks_view_id_idx on explore_clicks (view_id);

-- Only the backend reads and writes these, with the service key.
alter table explore_clicks enable row level security;
