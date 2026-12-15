-- A student's first steps (their first note, connecting their AI) are offered once. Null means
-- not done yet. Also in schema.sql. Safe to run more than once.

do $$
begin
  if not exists (
    select 1 from information_schema.columns
    where table_name = 'profiles' and column_name = 'first_run_done_at'
  ) then
    alter table profiles add column first_run_done_at timestamptz;
    -- Everyone who is already here has had their first steps.
    update profiles set first_run_done_at = created_at;
  end if;
end $$;
