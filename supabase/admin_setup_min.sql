create extension if not exists pgcrypto;
set search_path = public, extensions, pg_catalog;
create table if not exists public.admin_config (
  id         int primary key default 1 check (id = 1),
  pw_hash    text not null,
  updated_at timestamptz not null default now()
);
alter table public.admin_config enable row level security;
revoke all on table public.admin_config from public, anon, authenticated;
insert into public.admin_config (id, pw_hash)
values (1, crypt('여기에_별도_관리자_비번_입력', gen_salt('bf')))
on conflict (id) do update
  set pw_hash = excluded.pw_hash,
      updated_at = now();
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
create table if not exists public.app_devices (
  device_id  text not null,
  user_id    uuid not null references auth.users (id) on delete cascade,
  label      text,
  last_seen  timestamptz not null default now(),
  revoked    boolean not null default false,
  primary key (user_id, device_id)
);
alter table public.app_devices enable row level security;
revoke all on table public.app_devices from public, anon, authenticated;
create or replace function public.admin_pw_ok(p_pw text)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_hash text;
begin
  select pw_hash into v_hash from public.admin_config where id = 1;
  if v_hash is null then
    raise exception '관리자 비밀번호가 아직 설정되지 않았어요. Supabase SQL Editor에서 admin_setup.sql을 실행해 주세요.'
      using errcode = 'P0001';
  end if;
  if p_pw = ('여기에' || '_별도_관리자_비번_입력') then
    raise exception '관리자 비밀번호가 아직 설정되지 않았어요. admin_setup.sql의 비밀번호를 바꿔 다시 실행해 주세요.'
      using errcode = 'P0001';
  end if;
  if p_pw is null or p_pw = '' or crypt(p_pw, v_hash) <> v_hash then
    raise exception '관리자 비밀번호가 맞지 않아요' using errcode = 'P0001';
  end if;
  return true;
end;
$$;
revoke all on function public.admin_pw_ok(text) from public, anon, authenticated;
create or replace function public.admin_verify(p_pw text)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
begin
  perform public.admin_pw_ok(p_pw);
  return true;
end;
$$;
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
                     case when u.raw_user_meta_data ->> 'team' in ('beomil', 'choryang')
                          then u.raw_user_meta_data ->> 'team' end,
                     'beomil'
                   ),
           'active', coalesce(a.active, true),
           'created_at', u.created_at,
           'last_sign_in_at', u.last_sign_in_at
         ) order by u.created_at asc nulls last), '[]'::jsonb)
    into v_result
  from auth.users u
  left join public.admin_accounts a on a.user_id = u.id;
  return v_result;
end;
$$;
create or replace function public.admin_set_user_active(p_pw text, p_user_id uuid, p_active boolean)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_name text;
  v_team text;
begin
  perform public.admin_pw_ok(p_pw);
  if p_user_id is null then
    raise exception '사용자를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  select coalesce(
           nullif(u.raw_user_meta_data ->> 'display_name', ''),
           nullif(u.raw_user_meta_data ->> 'name', ''),
           ''
         ),
         case when u.raw_user_meta_data ->> 'team' in ('beomil', 'choryang')
              then u.raw_user_meta_data ->> 'team' else 'beomil' end
    into v_name, v_team
    from auth.users u
   where u.id = p_user_id;
  if not found then
    raise exception '사용자를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  insert into public.admin_accounts as a (user_id, name, team, active, updated_at)
  values (p_user_id, v_name, v_team, coalesce(p_active, true), now())
  on conflict (user_id) do update
    set active     = coalesce(p_active, true),
        name       = coalesce(nullif(a.name, ''), excluded.name),
        updated_at = now();
  return true;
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
         coalesce(a.active, true)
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
create or replace function public.admin_change_password(p_old_pw text, p_new_pw text)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
begin
  perform public.admin_pw_ok(p_old_pw);
  if p_new_pw is null or char_length(p_new_pw) < 6 then
    raise exception '새 관리자 비밀번호는 6자 이상으로 정해 주세요' using errcode = 'P0001';
  end if;
  if p_new_pw = ('여기에' || '_별도_관리자_비번_입력') then
    raise exception '플레이스홀더가 아닌 새 비밀번호를 입력해 주세요' using errcode = 'P0001';
  end if;
  update public.admin_config
     set pw_hash = crypt(p_new_pw, gen_salt('bf')),
         updated_at = now()
   where id = 1;
  return true;
end;
$$;
drop function if exists public.register_device(text, text);
create or replace function public.register_device(p_device_id text, p_label text, p_force_relogin boolean default false)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_uid uuid := auth.uid();
  v_did text := left(nullif(trim(coalesce(p_device_id, '')), ''), 80);
  v_label text := left(nullif(trim(coalesce(p_label, '')), ''), 80);
  v_force boolean := coalesce(p_force_relogin, false);
  v_unrevoke boolean := false;
  v_ok boolean;
begin
  if v_uid is null then
    raise exception '로그인이 필요해요' using errcode = 'P0001';
  end if;
  if v_did is null then
    return false;
  end if;
  if v_force then
    select exists (
      select 1
        from public.admin_accounts a
       where a.user_id = v_uid
         and a.active = true
    ) into v_unrevoke;
  end if;
  insert into public.app_devices as d (user_id, device_id, label, last_seen, revoked)
  values (v_uid, v_did, v_label, now(), false)
  on conflict (user_id, device_id) do update
    set label     = case when d.revoked and not v_unrevoke then d.label else coalesce(excluded.label, d.label) end,
        last_seen = case when d.revoked and not v_unrevoke then d.last_seen else now() end,
        revoked   = case when v_unrevoke then false else d.revoked end
  returning (not d.revoked) into v_ok;
  return coalesce(v_ok, false);
end;
$$;
create or replace function public.admin_list_devices(p_pw text)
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
           'user_id', d.user_id,
           'name', coalesce(
                     nullif(a.name, ''),
                     nullif(u.raw_user_meta_data ->> 'display_name', ''),
                     nullif(u.raw_user_meta_data ->> 'name', ''),
                     ''
                   ),
           'email', u.email,
           'device_id', d.device_id,
           'label', d.label,
           'last_seen', d.last_seen,
           'revoked', d.revoked
         ) order by d.last_seen desc), '[]'::jsonb)
    into v_result
  from public.app_devices d
  left join auth.users u on u.id = d.user_id
  left join public.admin_accounts a on a.user_id = d.user_id;
  return v_result;
end;
$$;
create or replace function public.admin_revoke_device(p_pw text, p_user_id uuid, p_device_id text)
returns boolean
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
begin
  perform public.admin_pw_ok(p_pw);
  if p_user_id is null or p_device_id is null or trim(p_device_id) = '' then
    raise exception '기기를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  update public.app_devices
     set revoked = true
   where user_id = p_user_id
     and device_id = p_device_id;
  if not found then
    raise exception '기기를 찾을 수 없어요' using errcode = 'P0001';
  end if;
  return true;
end;
$$;
revoke all on function public.admin_verify(text) from public, anon, authenticated;
revoke all on function public.admin_list_users(text) from public, anon, authenticated;
revoke all on function public.admin_set_user_active(text, uuid, boolean) from public, anon, authenticated;
revoke all on function public.admin_set_user_team(text, uuid, text) from public, anon, authenticated;
revoke all on function public.admin_change_password(text, text) from public, anon, authenticated;
revoke all on function public.register_device(text, text, boolean) from public, anon, authenticated;
revoke all on function public.admin_list_devices(text) from public, anon, authenticated;
revoke all on function public.admin_revoke_device(text, uuid, text) from public, anon, authenticated;
grant execute on function public.admin_verify(text) to authenticated;
grant execute on function public.admin_list_users(text) to authenticated;
grant execute on function public.admin_set_user_active(text, uuid, boolean) to authenticated;
grant execute on function public.admin_set_user_team(text, uuid, text) to authenticated;
grant execute on function public.admin_change_password(text, text) to authenticated;
grant execute on function public.register_device(text, text, boolean) to authenticated;
grant execute on function public.admin_list_devices(text) to authenticated;
grant execute on function public.admin_revoke_device(text, uuid, text) to authenticated;
notify pgrst, 'reload schema';
