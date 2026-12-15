-- The first admin comes with the setup token, not with being first. On an instance with no admin, a
-- sign-up that presents the setup token (SETUP_TOKEN, printed by the backend while there is no admin)
-- becomes the admin; any other sign-up is a student, as it is once an admin exists. Replaces the
-- 2-argument sign_up_profile of 20261008120000_first_admin.sql. Also in schema.sql. Safe to run more
-- than once.
--
-- Still one function under a lock, so two sign-ups at once can't both become the admin.
drop function if exists sign_up_profile(uuid, text);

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
