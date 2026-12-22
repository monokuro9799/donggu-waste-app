create extension if not exists pgcrypto;
set search_path = public, extensions, pg_catalog;

create table if not exists public.admin_accounts (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  name       text,
  team       text,
  active     boolean not null default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);
alter table public.admin_accounts enable row level security;
revoke all on table public.admin_accounts from public, anon, authenticated;

create table if not exists public.team_state (
  team       text primary key check (team in ('beomil', 'choryang')),
  state      jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid
);

do $$
declare
  v_data jsonb;
  v_at timestamptz;
  v_beomil jsonb;
  v_choryang jsonb;
begin
  select w.data, w.updated_at into v_data, v_at
    from public.waste_state w
   order by w.updated_at desc nulls last
   limit 1;
  if v_data is null or jsonb_typeof(v_data) <> 'object' then
    v_data := '{}'::jsonb;
  end if;
  select coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb) into v_beomil
    from jsonb_each(v_data) e
   where e.key like 'w.%'
     and e.key not like 'w.cfg.%'
     and e.key not like 'w.sync.%';
  select coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb) into v_choryang
    from jsonb_each(v_data) e
   where e.key like 't2.%'
     and e.key not like 't2.cfg.%'
     and e.key not like 't2.sync.%';
  insert into public.team_state (team, state, updated_at, updated_by)
  values ('beomil', v_beomil, coalesce(v_at, now()), null)
  on conflict (team) do nothing;
  insert into public.team_state (team, state, updated_at, updated_by)
  values ('choryang', v_choryang, coalesce(v_at, now()), null)
  on conflict (team) do nothing;
end;
$$;

insert into public.admin_accounts (user_id, name, team, active, created_at, updated_at)
select u.id,
       coalesce(nullif(u.raw_user_meta_data ->> 'display_name', ''), nullif(u.raw_user_meta_data ->> 'name', ''), ''),
       case when u.raw_user_meta_data ->> 'team' in ('beomil', 'choryang') then u.raw_user_meta_data ->> 'team' else 'beomil' end,
       true,
       coalesce(u.created_at, now()),
       now()
  from auth.users u
on conflict (user_id) do nothing;

create or replace function public.is_approved_user()
returns boolean
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select exists (
    select 1
      from public.admin_accounts a
     where a.user_id = auth.uid()
       and a.active = true
  );
$$;

create or replace function public.my_team()
returns text
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select coalesce(
    (select a.team
       from public.admin_accounts a
      where a.user_id = auth.uid()
        and a.team in ('beomil', 'choryang')
      limit 1),
    (select u.raw_user_meta_data ->> 'team'
       from auth.users u
      where u.id = auth.uid()
        and u.raw_user_meta_data ->> 'team' in ('beomil', 'choryang')
      limit 1),
    'beomil'
  );
$$;

create or replace function public.check_my_approval()
returns boolean
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select public.is_approved_user();
$$;

alter table public.team_state enable row level security;
revoke all on table public.team_state from public, anon;
grant select, insert, update on table public.team_state to authenticated;

drop policy if exists "team_state_select_approved" on public.team_state;
create policy "team_state_select_approved" on public.team_state
  for select
  to authenticated
  using (public.is_approved_user());

drop policy if exists "team_state_insert_own_team" on public.team_state;
create policy "team_state_insert_own_team" on public.team_state
  for insert
  to authenticated
  with check (public.is_approved_user() and team = public.my_team());

drop policy if exists "team_state_update_own_team" on public.team_state;
create policy "team_state_update_own_team" on public.team_state
  for update
  to authenticated
  using (public.is_approved_user() and team = public.my_team())
  with check (public.is_approved_user() and team = public.my_team());

revoke all on function public.is_approved_user() from public, anon;
revoke all on function public.my_team() from public, anon;
revoke all on function public.check_my_approval() from public, anon;
grant execute on function public.is_approved_user() to authenticated;
grant execute on function public.my_team() to authenticated;
grant execute on function public.check_my_approval() to authenticated;

create or replace function public.admin_list_users(p_pw text)
returns jsonb
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_result jsonb;
begin
  perform public.admin_pw_ok(p_pw);
  select coalesce(jsonb_agg(jsonb_build_object(
           'id', u.id,
           'name', coalesce(
                     nullif(a.name, ''),
                     nullif(u.raw_user_meta_data ->> 'display_name', ''),
                     nullif(u.raw_user_meta_data ->> 'name', ''),
                     ''
                   ),
           'email', u.email,
           'team', coalesce(
                     case when a.team in ('beomil', 'choryang') then a.team end,
                     case when u.raw_user_meta_data ->> 'team' in ('beomil', 'choryang') then u.raw_user_meta_data ->> 'team' end,
                     'beomil'
                   ),
           'active', coalesce(a.active, false),
           'created_at', u.created_at,
           'last_sign_in_at', u.last_sign_in_at
         ) order by u.created_at asc nulls last), '[]'::jsonb)
    into v_result
  from auth.users u
  left join public.admin_accounts a on a.user_id = u.id;
  return v_result;
end;
$$;

create or replace function public.admin_set_user_team(p_pw text, p_user_id uuid, p_team text)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_name text;
  v_active boolean;
begin
  perform public.admin_pw_ok(p_pw);
  if p_user_id is null then
    raise exception '사용자를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  if p_team is null or p_team not in ('beomil', 'choryang') then
    raise exception '팀 값이 올바르지 않아요 (beomil 또는 choryang)' using errcode = 'P0001';
  end if;
  select coalesce(
           nullif(u.raw_user_meta_data ->> 'display_name', ''),
           nullif(u.raw_user_meta_data ->> 'name', ''),
           ''
         ),
         coalesce(a.active, false)
    into v_name, v_active
    from auth.users u
    left join public.admin_accounts a on a.user_id = u.id
   where u.id = p_user_id;
  if not found then
    raise exception '사용자를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  insert into public.admin_accounts as a (user_id, name, team, active, updated_at)
  values (p_user_id, v_name, p_team, v_active, now())
  on conflict (user_id) do update
    set team       = excluded.team,
        name       = coalesce(nullif(a.name, ''), excluded.name),
        updated_at = now();
  begin
    update auth.users
       set raw_user_meta_data = coalesce(raw_user_meta_data, '{}'::jsonb)
                                || jsonb_build_object('team', p_team)
     where id = p_user_id;
  exception when others then
    null;
  end;
  return true;
end;
$$;

create or replace function public.admin_upsert_team_state(p_pw text, p_team text, p_state jsonb)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
begin
  perform public.admin_pw_ok(p_pw);
  if p_team is null or p_team not in ('beomil', 'choryang') then
    raise exception '팀 값이 올바르지 않아요 (beomil 또는 choryang)' using errcode = 'P0001';
  end if;
  insert into public.team_state (team, state, updated_at, updated_by)
  values (p_team, coalesce(p_state, '{}'::jsonb), now(), auth.uid())
  on conflict (team) do update
    set state      = excluded.state,
        updated_at = now(),
        updated_by = auth.uid();
  return true;
end;
$$;

revoke all on function public.admin_list_users(text) from public, anon, authenticated;
revoke all on function public.admin_set_user_team(text, uuid, text) from public, anon, authenticated;
revoke all on function public.admin_upsert_team_state(text, text, jsonb) from public, anon, authenticated;
grant execute on function public.admin_list_users(text) to authenticated;
grant execute on function public.admin_set_user_team(text, uuid, text) to authenticated;
grant execute on function public.admin_upsert_team_state(text, text, jsonb) to authenticated;

notify pgrst, 'reload schema';
