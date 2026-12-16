-- Explore mode: private spaces to wander through a topic, one generated OpenUI view at a time.
-- A session holds the topic's regions, the person's preferences, the trail of view ids and the
-- tool spend; each view holds one generated page and its map links. Safe to run twice.
create table if not exists explore_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  topic text not null default '',
  regions jsonb not null default '[]'::jsonb,
  prefs jsonb not null default '{}'::jsonb,
  trail jsonb not null default '[]'::jsonb,
  cost_usd numeric not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists explore_views (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references explore_sessions(id) on delete cascade,
  parent_id uuid references explore_views(id) on delete set null,
  edge text not null check (edge in ('start', 'deeper', 'beside', 'compare', 'what_if', 'rewrite', 'asked', 'ghost')),
  title text not null default '',
  icon text not null default '',
  region text not null default '',
  summary text not null default '',
  source text not null default '',
  sources jsonb not null default '[]'::jsonb,
  related jsonb not null default '[]'::jsonb,
  ghosts jsonb not null default '[]'::jsonb,
  known boolean not null default false,
  position jsonb,
  created_at timestamptz not null default now()
);

-- Each person's default preferences for new Explore sessions.
create table if not exists explore_prefs (
  user_id uuid primary key references profiles(id) on delete cascade,
  prefs jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

create index if not exists explore_sessions_user_id_idx on explore_sessions (user_id, created_at desc);
create index if not exists explore_views_session_id_idx on explore_views (session_id, created_at);
create index if not exists explore_views_parent_id_idx on explore_views (parent_id) where parent_id is not null;

-- Only the backend reads and writes these, with the service key; every query filters by user_id.
alter table explore_sessions enable row level security;
alter table explore_views enable row level security;
alter table explore_prefs enable row level security;
