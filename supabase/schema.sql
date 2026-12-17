-- Kolmi schema. Paste this into the Supabase SQL editor.
-- Run it once per instance (one instance per class).
-- Kept in sync with supabase/migrations/, which hold each change for an existing instance.

create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null,
  role text not null default 'student' check (role in ('student', 'admin')),
  -- What they may do, apart from their role: active, pending (waiting for an admin) or blocked.
  -- Also in migrations/20261007120000_users.sql.
  status text not null default 'active' check (status in ('active', 'pending', 'blocked')),
  -- The profile photo's key in the public `avatars` bucket. Also in migrations/20261015120000_avatars.sql.
  avatar_path text,
  -- Opt-in for Route leaderboards. Also in migrations/20261201120000_routes.sql.
  leaderboard_enabled boolean not null default false,
  -- When their first steps (a first note, connecting their AI) were done or skipped; null: not yet.
  -- Also in migrations/20261215130000_first_run.sql.
  first_run_done_at timestamptz,
  created_at timestamptz not null default now()
);

-- Content: one tree of nodes. A section groups, a page holds the content.
create table if not exists nodes (
  id bigserial primary key,
  parent_id bigint references nodes(id) on delete cascade,
  kind text not null default 'page' check (kind in ('section', 'page')),
  title text not null,
  description text not null default '',
  icon text,
  color text,
  position int not null default 0,
  on_home boolean not null default false,
  -- Set on Route nodes (hidden from the normal notes tree). Also in migrations/20261201120000_routes.sql.
  route_kind text check (route_kind in ('route', 'group', 'topic', 'theory', 'practice')),
  route_key text,
  -- The text of a Route page as a JSON document; see migrations/20261202120000_route_data.sql.
  route_data jsonb,
  content_md text not null default '',   -- Markdown, derived for the RAG
  rebuild_started_at timestamptz,
  content_web text not null default '',  -- OpenUI Lang the frontend paints
  updated_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

-- Previous versions of a page, saved on every AI change.
create table if not exists node_versions (
  id bigserial primary key,
  node_id bigint not null references nodes(id) on delete cascade,
  content_md text not null default '',
  content_web text not null default '',
  created_at timestamptz not null default now()
);

create table if not exists notes (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  content text not null,
  format text not null default 'text'
    check (format in ('text', 'markdown')),  -- markdown comes from the notes editor
  node_id bigint references nodes(id) on delete set null,
  status text not null default 'pending'
    check (status in ('pending', 'processed', 'discarded')),
  -- Where it was left from, and the page it came from if it was a link. Also in
  -- migrations/20261006120000_sources.sql.
  source text not null default 'web' check (source in ('web', 'chat', 'mcp')),
  source_url text,
  created_at timestamptz not null default now()
);

-- Files on a page or on a note. Also in migrations/20261003130000_files.sql.
create table if not exists files (
  id bigserial primary key,
  node_id bigint references nodes(id) on delete cascade,
  note_id bigint references notes(id) on delete cascade,
  name text not null,
  size bigint not null,
  mime text not null default 'application/octet-stream',
  path text not null,  -- the object's key in the `files` bucket
  -- Who added it. A file on a shared page stays when its author's account goes, with no author;
  -- a note's files go with the note. Also in migrations/20261007120000_users.sql.
  user_id uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  -- A file belongs to a page or to a note, never both: the pass moves it from one to the other.
  constraint files_belongs_check check (num_nonnulls(node_id, note_id) = 1)
);

create index if not exists files_node_id_idx on files (node_id);
create index if not exists files_note_id_idx on files (note_id);

-- Videos on a Route's nodes: the whole course, a group or a topic. Also in
-- migrations/20261216150000_route_videos.sql.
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

-- One row per daily AI pass.
create table if not exists ai_passes (
  id bigserial primary key,
  status text not null default 'running'
    check (status in ('running', 'done', 'failed')),
  model text,
  stats jsonb not null default '{}'::jsonb,
  error text,
  started_at timestamptz not null default now(),
  finished_at timestamptz
);

-- What the AI did, one entry per note or page touched.
create table if not exists ai_log (
  id bigserial primary key,
  pass_id bigint references ai_passes(id) on delete cascade,
  note_id bigint references notes(id) on delete set null,
  node_id bigint references nodes(id) on delete set null,
  action text not null check (action in ('created', 'updated', 'discarded', 'flagged')),
  reason text not null default '',
  -- Who asked and through what; the daily pass has no user. Also in
  -- migrations/20261006120000_sources.sql.
  user_id uuid references profiles(id) on delete set null,
  source text not null default 'pass' check (source in ('pass', 'chat', 'mcp', 'web')),
  created_at timestamptz not null default now()
);

-- What the backend filters and joins on. Also in
-- migrations/20261002130000_indexes_and_note_format.sql.
create index if not exists notes_status_idx on notes (status);
create index if not exists notes_user_id_idx on notes (user_id);
create index if not exists notes_node_id_idx on notes (node_id);
create index if not exists nodes_parent_position_idx on nodes (parent_id, position);
create index if not exists node_versions_node_id_idx on node_versions (node_id);
create index if not exists ai_log_pass_id_idx on ai_log (pass_id);
create index if not exists ai_log_note_id_idx on ai_log (note_id);
create index if not exists ai_log_created_at_idx on ai_log (created_at desc);
create index if not exists ai_passes_started_at_idx on ai_passes (started_at desc);

-- The class settings: one row per instance. class_language is the language the AI writes
-- the shared notes and pages in. Also in migrations/20261002120000_settings.sql.
create table if not exists settings (
  id smallint primary key default 1 check (id = 1),
  class_language text not null default 'en',
  updated_at timestamptz not null default now()
);

-- When the daily pass runs: on or off, the times (HH:MM, Europe/Madrid) and the ISO weekdays
-- (1 Monday to 7 Sunday). Also in migrations/20261003120000_pass_schedule.sql.
alter table settings add column if not exists pass_enabled boolean not null default true;
alter table settings add column if not exists pass_times text[] not null default '{03:00}';
alter table settings add column if not exists pass_days smallint[] not null default '{1,2,3,4,5,6,7}';

-- The class's weekly timetable, for everyone to see (not the pass's own schedule above). On
-- or off, its days (ISO weekdays, 1 Monday to 7 Sunday, same shape as pass_days), when the
-- week starts and ends, and the breaks that run across every day. Also in
-- migrations/20261004100000_schedule.sql and 20261004110000_schedule_days_as_weekdays.sql.
alter table settings add column if not exists schedule_enabled boolean not null default false;
alter table settings add column if not exists schedule_days smallint[] not null default '{1,2,3,4,5}';
alter table settings add column if not exists schedule_start text not null default '08:10';
alter table settings add column if not exists schedule_end text not null default '15:20';
alter table settings add column if not exists schedule_breaks jsonb not null default '[]';
-- A real session's length in minutes, so dragging a slot in Admin always lands on a real
-- session (one, or two back to back), never an odd length.
alter table settings add column if not exists schedule_session_minutes smallint not null default 50;

-- The chat: off until an admin turns it on, with a daily message cap per student once it is.
-- Also in migrations/20261004140000_chat.sql.
alter table settings add column if not exists chat_enabled boolean not null default false;
alter table settings add column if not exists chat_daily_limit smallint not null default 20;

-- For when the class code leaks: new sign-ups wait for an admin. Also in
-- migrations/20261007120000_users.sql.
alter table settings add column if not exists signups_need_approval boolean not null default false;

-- How many notes a student may leave a day through their AI (the MCP); admins have no cap. Also in
-- migrations/20261009120000_api_tokens.sql.
alter table settings add column if not exists mcp_daily_notes smallint not null default 30;

-- How many bug reports a student may send a day; admins have no cap. Also in
-- migrations/20261013120000_bug_reports.sql.
alter table settings add column if not exists bug_report_daily_limit smallint not null default 5;

-- Bug reports: a student reports a problem with the app, an agent judges it and a genuine one
-- becomes a GitHub issue. Also in migrations/20261013120000_bug_reports.sql.
create table if not exists bug_reports (
  id bigserial primary key,
  user_id uuid references profiles(id) on delete set null,
  title text not null,
  body text not null,
  page_path text,
  -- browser, screen width, theme and language, sent by the app; nothing that identifies the person
  environment text,
  -- pending: judged and waiting (or not judged yet); issue: filed; discarded: judged not genuine.
  status text not null default 'pending' check (status in ('pending', 'issue', 'discarded', 'failed')),
  -- {genuine, severity, title, body, reason}, or {error} when it failed
  verdict jsonb,
  issue_url text,
  created_at timestamptz not null default now()
);

create index if not exists bug_reports_user_id_idx on bug_reports (user_id, created_at desc);

-- Where a report came from, for the issue. Also in migrations/20261013140000_bug_report_environment.sql.
alter table bug_reports add column if not exists environment text;

-- Personal tokens, for the MCP: `kolmi_` and a random string, shown once; only its SHA-256 hash is
-- kept. Also in migrations/20261009120000_api_tokens.sql.
create table if not exists api_tokens (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  name text not null,
  token_hash text not null unique,
  prefix text not null,
  last_used_at timestamptz,
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create index if not exists api_tokens_user_id_idx on api_tokens (user_id);

-- One slot in the week: a class, a shift, a meeting. `node_id` links it to a page or section
-- (its title and colour are used when the slot has none of its own); null for a slot with no
-- page, such as a subject the class notes don't cover.
create table if not exists schedule_events (
  id bigint generated by default as identity primary key,
  node_id bigint references nodes(id) on delete set null,
  day smallint not null check (day >= 0 and day <= 6),
  start_time text not null,
  end_time text not null,
  title text,
  detail text,
  color text,
  created_at timestamptz not null default now()
);

-- Live notes: one person writes during a class and the rest watch the text appear. Also in
-- migrations/20261014120000_live_notes.sql.
create table if not exists live_notes (
  id bigserial primary key,
  -- Kept as a record if the author leaves the class.
  author_id uuid references profiles(id) on delete set null,
  title text not null,
  -- The timetable slot that was on when the session started, if any.
  event_id bigint references schedule_events(id) on delete set null,
  -- The author's note this session mirrors, if any (migrations/20261014140000_live_notes_note_link.sql).
  note_id bigint references notes(id) on delete set null,
  -- Plain text or Markdown, as written.
  content text not null default '',
  -- Off until the author shares it: until then only the author sees it.
  shared boolean not null default false,
  ended_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists live_notes_updated_at_idx on live_notes (updated_at desc);

-- Routes: per-user page completion and exercise attempts for guided courses. Also in
-- migrations/20261201120000_routes.sql.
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

-- The course generator's runs: what each agent produced and the Route it made. Also in
-- migrations/20261211120000_course_runs.sql.
create table if not exists course_runs (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  status text not null default 'running' check (status in ('running', 'done', 'failed')),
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

-- Explore mode: private wanderings, one generated OpenUI view at a time. Also in
-- migrations/20261216120000_explore.sql. Embeddings are added by
-- migrations/20261216130000_explore_embeddings.sql and the atomic budget functions by
-- migrations/20261216140000_explore_budget.sql.
create extension if not exists vector with schema extensions;

create table if not exists explore_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  topic text not null default '',
  regions jsonb not null default '[]'::jsonb,
  prefs jsonb not null default '{}'::jsonb,
  trail jsonb not null default '[]'::jsonb,
  -- Revisit links {from, to, kind}, so reusing a view adds an edge without rewriting it.
  links jsonb not null default '[]'::jsonb,
  -- Elicitive UI counters and implicit behaviour signals (also in the embeddings migration).
  asks jsonb not null default '{"asks_shown": 0, "asks_answered": 0}'::jsonb,
  signals jsonb not null default '{}'::jsonb,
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
  -- Title + summary embedding (nullable; also in migrations/20261216130000_explore_embeddings.sql).
  embedding extensions.vector(1536),
  -- Optional elicitive ask {piece, axis, prompt, options, answered} attached to one piece.
  ask jsonb,
  created_at timestamptz not null default now()
);

-- Each person's default preferences for new Explore sessions.
create table if not exists explore_prefs (
  user_id uuid primary key references profiles(id) on delete cascade,
  prefs jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- Explore's prediction log: what each view offered and what the person clicked (also in
-- migrations/20261217120000_explore_clicks.sql). Deleted with its session or person.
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

create index if not exists explore_sessions_user_id_idx on explore_sessions (user_id, created_at desc);
create index if not exists explore_views_session_id_idx on explore_views (session_id, created_at);
create index if not exists explore_views_parent_id_idx on explore_views (parent_id) where parent_id is not null;

-- Explore's atomic Monid budget: reserve a run's maximum cost before it starts, then adjust to
-- the reported cost (also in migrations/20261216140000_explore_budget.sql). Concurrent runs
-- cannot take the session past its budget.
create or replace function explore_reserve_cost(
  p_session uuid,
  p_user uuid,
  p_amount numeric,
  p_budget numeric
)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
  reserved boolean := false;
begin
  if p_amount is null or p_amount < 0 then
    return false;
  end if;
  update explore_sessions
     set cost_usd = round(cost_usd + p_amount, 6),
         updated_at = now()
   where id = p_session
     and user_id = p_user
     and cost_usd + p_amount <= p_budget;
  if found then
    reserved := true;
  end if;
  return reserved;
end;
$$;

create or replace function explore_adjust_cost(
  p_session uuid,
  p_user uuid,
  p_delta numeric
)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
  total numeric;
begin
  update explore_sessions
     set cost_usd = greatest(0, round(cost_usd + coalesce(p_delta, 0), 6)),
         updated_at = now()
   where id = p_session
     and user_id = p_user
   returning cost_usd into total;
  return total;
end;
$$;

revoke all on function explore_reserve_cost(uuid, uuid, numeric, numeric)
  from public, anon, authenticated;
revoke all on function explore_adjust_cost(uuid, uuid, numeric)
  from public, anon, authenticated;

-- One question asked and its answer, so the daily cap can be counted; a student's own history
-- too, though nothing reads it back yet.
create table if not exists chat_messages (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  question text not null,
  answer text not null default '',
  sources bigint[] not null default '{}',
  created_at timestamptz not null default now()
);

create index if not exists chat_messages_user_id_created_at_idx
  on chat_messages (user_id, created_at);

-- A write the chat proposed and the person confirms or cancels. result is the tool's answer or
-- the error.
create table if not exists chat_proposals (
  id bigserial primary key,
  message_id bigint not null references chat_messages(id) on delete cascade,
  user_id uuid not null references profiles(id) on delete cascade,
  tool text not null,
  args jsonb not null default '{}',
  status text not null default 'pending' check (status in ('pending', 'running', 'done', 'cancelled')),
  result text,
  created_at timestamptz not null default now(),
  decided_at timestamptz
);

create index if not exists chat_proposals_message_id_idx on chat_proposals (message_id);

-- The search index over pages: each page cut into chunks, each with its embedding and a
-- full-text vector, so a question finds meaning and exact words alike. Also in
-- migrations/20261010130000_page_chunks.sql. Following Supabase's guides:
-- https://supabase.com/docs/guides/ai/semantic-search (pgvector),
-- https://supabase.com/docs/guides/ai/hybrid-search (full text + semantic) and
-- https://supabase.com/docs/guides/ai/vector-indexes/hnsw (the index).
create extension if not exists vector with schema extensions;

create table if not exists page_chunks (
  id bigserial primary key,
  node_id bigint not null references nodes(id) on delete cascade,
  position int not null,
  heading text not null default '',
  content text not null,
  -- sha256 of the page's whole content_md, the same on all its chunks: how the index knows a
  -- page changed.
  content_hash text not null,
  embedding extensions.vector(1536) not null,
  fts tsvector generated always as (to_tsvector('simple', heading || ' ' || content)) stored,
  created_at timestamptz not null default now()
);

create index if not exists page_chunks_node_id_idx on page_chunks (node_id);
create index if not exists page_chunks_embedding_idx
  on page_chunks using hnsw (embedding extensions.vector_cosine_ops);
create index if not exists page_chunks_fts_idx on page_chunks using gin (fts);

-- Hybrid search with Reciprocal Rank Fusion, from
-- https://supabase.com/docs/guides/ai/hybrid-search: the best chunks by full text and by
-- cosine distance, each ranked, then fused as the sum of weight / (rrf_k + rank).
create or replace function match_page_chunks(
  query_text text,
  query_embedding extensions.vector(1536),
  match_count int default 8,
  full_text_weight float default 1,
  semantic_weight float default 1,
  rrf_k int default 50
)
returns table (id bigint, node_id bigint, heading text, content text, score float)
language sql
set search_path = public, extensions
as $$
  with full_text as (
    select
      c.id,
      row_number() over (
        order by ts_rank_cd(c.fts, websearch_to_tsquery('simple', query_text)) desc
      ) as rank_ix
    from page_chunks c
    where c.fts @@ websearch_to_tsquery('simple', query_text)
    order by rank_ix
    limit least(match_count, 30) * 2
  ),
  semantic as (
    select
      c.id,
      row_number() over (order by c.embedding <=> query_embedding) as rank_ix
    from page_chunks c
    order by rank_ix
    limit least(match_count, 30) * 2
  )
  select
    pc.id,
    pc.node_id,
    pc.heading,
    pc.content,
    (
      coalesce(full_text_weight / (rrf_k + full_text.rank_ix), 0.0) +
      coalesce(semantic_weight / (rrf_k + semantic.rank_ix), 0.0)
    )::float as score
  from full_text
  full outer join semantic on full_text.id = semantic.id
  join page_chunks pc on pc.id = coalesce(full_text.id, semantic.id)
  order by score desc
  limit least(match_count, 30);
$$;

-- No seed row: until the admin first saves, the backend uses CLASS_LANGUAGE.

-- Whether the caller is an admin. Security definer so it can read profiles, which has RLS
-- on and no policies of its own.
create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles where id = auth.uid() and role = 'admin'
  );
$$;

-- RLS on, with no public policies: only the backend (service role) gets in.
alter table profiles enable row level security;
alter table nodes enable row level security;
alter table node_versions enable row level security;
alter table notes enable row level security;
alter table ai_passes enable row level security;
alter table ai_log enable row level security;
alter table settings enable row level security;
alter table files enable row level security;
alter table schedule_events enable row level security;
alter table chat_messages enable row level security;
alter table course_runs enable row level security;
alter table explore_sessions enable row level security;
alter table explore_views enable row level security;
alter table explore_prefs enable row level security;
alter table explore_clicks enable row level security;
alter table chat_proposals enable row level security;
alter table page_chunks enable row level security;
alter table api_tokens enable row level security;
alter table bug_reports enable row level security;
alter table live_notes enable row level security;
alter table route_page_progress enable row level security;
alter table route_exercise_results enable row level security;

-- settings is the one exception: everyone signed in reads it, only admins write it. The
-- backend still goes through the service role.
drop policy if exists "settings_read" on settings;
create policy "settings_read" on settings
  for select to authenticated using (true);

drop policy if exists "settings_admin_insert" on settings;
create policy "settings_admin_insert" on settings
  for insert to authenticated with check (public.is_admin());

drop policy if exists "settings_admin_update" on settings;
create policy "settings_admin_update" on settings
  for update to authenticated using (public.is_admin()) with check (public.is_admin());

-- Signing up: on an instance with no admin, a sign-up that presents the setup token becomes the
-- admin, let in at once; anyone else is a student, pending while the class asks for approval. One
-- function decides and inserts under a lock, so two sign-ups at once can't both become the admin.
-- Also in migrations/20261215120000_setup_token_admin.sql.
create or replace function sign_up_profile(p_id uuid, p_name text, p_admin boolean default false)
returns profiles
language plpgsql
security definer
set search_path = public
as $$
declare
  created profiles;
begin
  perform pg_advisory_xact_lock(hashtext('kolmi.sign_up_profile'));
  if p_admin and not exists (select 1 from profiles where role = 'admin') then
    insert into profiles (id, name, role, status)
    values (p_id, p_name, 'admin', 'active')
    returning * into created;
  else
    insert into profiles (id, name, role, status)
    values (
      p_id,
      p_name,
      'student',
      case
        when coalesce((select signups_need_approval from settings where id = 1), false) then 'pending'
        else 'active'
      end
    )
    returning * into created;
  end if;
  return created;
end;
$$;

-- Only the backend calls it, with the service role.
revoke all on function sign_up_profile(uuid, text, boolean) from public, anon, authenticated;

-- Private bucket: the backend uploads, and hands out short-lived signed links to download.
insert into storage.buckets (id, name, public) values ('files', 'files', false)
on conflict (id) do nothing;

-- Public bucket for profile photos: the names are random, and only members are handed the link.
insert into storage.buckets (id, name, public) values ('avatars', 'avatars', true)
on conflict (id) do nothing;

-- Members may download the notebook and their own notes unless disabled.
alter table public.settings add column if not exists export_enabled boolean not null default true;
