-- Routes v1: guided courses made of topics, each with a theory and a practice page,
-- per-user progress and an opt-in leaderboard. Also in schema.sql. Safe to run more than once.

alter table nodes add column if not exists route_kind text
  check (route_kind in ('route', 'group', 'topic', 'theory', 'practice'));
alter table nodes add column if not exists route_key text;

alter table profiles add column if not exists leaderboard_enabled boolean not null default false;

create table if not exists route_page_progress (
  user_id uuid not null references profiles(id) on delete cascade,
  page_id bigint not null references nodes(id) on delete cascade,
  completed_at timestamptz not null default now(),
  primary key (user_id, page_id)
);

create table if not exists route_exercise_results (
  user_id uuid not null references profiles(id) on delete cascade,
  page_id bigint not null references nodes(id) on delete cascade,
  exercise_id text not null,
  attempts integer not null default 0,
  first_try boolean not null default false,
  used_assistant boolean not null default false,
  solved_at timestamptz,
  primary key (user_id, page_id, exercise_id)
);

create index if not exists nodes_route_kind_idx
  on nodes (route_kind) where route_kind is not null;
create index if not exists nodes_route_key_idx
  on nodes (route_key) where route_key is not null;
create index if not exists profiles_leaderboard_enabled_idx
  on profiles (id) where leaderboard_enabled = true and status = 'active';
create index if not exists route_page_progress_page_id_idx
  on route_page_progress (page_id);
create index if not exists route_exercise_results_page_id_idx
  on route_exercise_results (page_id);

-- RLS on, with no public policies: only the backend (service role) gets in.
alter table route_page_progress enable row level security;
alter table route_exercise_results enable row level security;
