alter table explore_views
  add column if not exists what_ifs jsonb not null default '[]'::jsonb;
