-- Explore's atomic Monid budget: a run reserves its maximum cost before starting and reconciles
-- the reservation with the reported cost after it finishes. Concurrent runs cannot overspend the
-- session budget. Safe to run twice.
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

-- Only the backend calls these, with the service role.
revoke all on function explore_reserve_cost(uuid, uuid, numeric, numeric)
  from public, anon, authenticated;
revoke all on function explore_adjust_cost(uuid, uuid, numeric)
  from public, anon, authenticated;
