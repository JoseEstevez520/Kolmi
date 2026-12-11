-- The course generator: one row per course asked for, with what each of its agents produced, so
-- the screen can follow it and a person can see why a course came out as it did. The course
-- itself is a Route in `nodes`; `route_id` points to it once it is saved. Safe to run twice.
create table if not exists course_runs (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  status text not null default 'running' check (status in ('running', 'done', 'failed')),
  -- config, plan, screens, review, save, then done or failed
  stage text not null default 'config',
  request text not null default '',
  settings jsonb not null default '{}'::jsonb,
  stages jsonb not null default '{}'::jsonb,
  route_id bigint references nodes(id) on delete set null,
  error text,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);

create index if not exists course_runs_user_id_idx on course_runs (user_id, started_at desc);
create index if not exists course_runs_route_id_idx on course_runs (route_id) where route_id is not null;

-- Only the backend reads it, with the service key.
alter table course_runs enable row level security;
