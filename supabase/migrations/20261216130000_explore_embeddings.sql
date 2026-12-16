-- Explore views keep an optional embedding of title + summary for duplicate suppression,
-- related/ghost reranking and map positions by meaning. Nullable: without EMBEDDING_API_KEY
-- Explore works exactly as before. Explore views also keep an optional elicitive ask attached to
-- one piece (the save shape is validated in the backend). Explore sessions keep the revisit links
-- added when a view is reused, the counts of asks shown/answered and implicit behaviour signals.
-- Safe to run twice.
create extension if not exists vector with schema extensions;

alter table explore_views
  add column if not exists embedding extensions.vector(1536);

alter table explore_views
  add column if not exists ask jsonb;

alter table explore_sessions
  add column if not exists links jsonb not null default '[]'::jsonb;

alter table explore_sessions
  add column if not exists asks jsonb not null default '{"asks_shown": 0, "asks_answered": 0}'::jsonb;

alter table explore_sessions
  add column if not exists signals jsonb not null default '{}'::jsonb;
