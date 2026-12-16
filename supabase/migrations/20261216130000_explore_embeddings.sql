-- Explore views keep an optional embedding of title + summary for duplicate suppression,
-- related/ghost reranking and map positions by meaning. Nullable: without EMBEDDING_API_KEY
-- Explore works exactly as before. Explore sessions keep the revisit links added when a view
-- is reused, so a revisit never rewrites the reused view's own parent and edge. Safe to run twice.
create extension if not exists vector with schema extensions;

alter table explore_views
  add column if not exists embedding extensions.vector(1536);

alter table explore_sessions
  add column if not exists links jsonb not null default '[]'::jsonb;
