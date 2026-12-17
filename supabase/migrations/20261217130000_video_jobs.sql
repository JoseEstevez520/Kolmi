-- Lesson videos: one row per video asked for. A plan (OpenUI Lang) is drafted first (`planned`),
-- an admin asks for the render (`queued`), the video worker takes it (`rendering`) and leaves an
-- MP4 in the private `videos` bucket (`done`). Nothing is published from here. Safe to run twice.
create table if not exists video_jobs (
  id bigserial primary key,
  user_id uuid not null references profiles(id) on delete cascade,
  node_id bigint references nodes(id) on delete set null,
  status text not null default 'planned'
    check (status in ('planned', 'queued', 'rendering', 'done', 'failed')),
  -- plan, voice, layout, render, upload, then done or failed
  stage text not null default 'plan',
  subject text not null default 'general',
  title text not null default '',
  instruction text not null default '',
  source text not null,                       -- the plan, in OpenUI Lang
  usage jsonb not null default '{}'::jsonb,   -- tokens the planner's model billed
  stages jsonb not null default '{}'::jsonb,  -- what each stage measured (voice, layout, render)
  video_path text,                            -- the object's key in the `videos` bucket
  duration_seconds double precision,
  size_bytes bigint,
  error text,
  created_at timestamptz not null default now(),
  queued_at timestamptz,
  started_at timestamptz,
  finished_at timestamptz
);

create index if not exists video_jobs_status_idx on video_jobs (status, queued_at);
create index if not exists video_jobs_user_id_idx on video_jobs (user_id, created_at desc);

-- Only the backend reads it, with the service key.
alter table video_jobs enable row level security;

-- Private bucket: the worker uploads, and the backend hands out short-lived signed links.
-- Also holds the images a plan references, under jobs/<id>/images/, so a re-render is offline.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('videos', 'videos', false, 52428800, array['video/mp4', 'image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do nothing;
