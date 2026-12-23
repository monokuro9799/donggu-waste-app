-- 동구 대형폐기물 수거 — 관리자(2차 비밀번호) 1회성 설정 SQL (v12)
-- ============================================================================
-- 사용법
--   1) 아래 '여기에_별도_관리자_비번_입력' 부분(insert 문의 값)을 로그인 비밀번호와 완전히 다른
--      관리자 전용 비밀번호로 바꿉니다 (따옴표 안 · 6자 이상 권장).
--      ※ 전체 바꾸기(모든 항목 바꾸기)로 바꿔도 안전하게 동작합니다.
--   2) Supabase Dashboard → SQL Editor → New query 에 이 파일 전체를 붙여넣고 Run (한 번만).
--   3) 관리자 비밀번호는 DB 안에 bcrypt 해시(pgcrypto crypt)로만 저장됩니다.
--      앱(index.html)이나 GitHub 저장소에는 어떤 형태로도 저장되지 않습니다.
--   4) 다시 실행하면 admin_config 의 비밀번호가 이 파일의 값으로 덮어써집니다.
--      (앱의 '관리자 비밀번호 변경'으로 바꾼 뒤에는 이 파일을 다시 실행하지 마세요.)
--   5) 기존 public.waste_state 테이블·RLS 정책은 이 파일에서 건드리지 않습니다.
--   6) 접속 기기 관리(public.app_devices · register_device · admin_list_devices · admin_revoke_device)가
--      함께 들어 있어, 관리자 화면에서 어느 폰이 로그인되어 있는지 확인하고 다른 폰을 강제 로그아웃할 수 있습니다.
-- ============================================================================

create extension if not exists pgcrypto;

-- Supabase 는 pgcrypto 를 extensions 스키마에 설치하므로, 이 스크립트의 crypt()/gen_salt() 가
-- 어느 스키마에 있든 찾도록 search_path 를 지정한다 (RPC 함수들도 각각 search_path 고정).
set search_path = public, extensions, pg_catalog;

-- ----------------------------------------------------------------------------
-- 1) 관리자 비밀번호 해시 (1행 전용: id = 1)
--    · RLS ON + 정책 없음 + 권한 회수 → 앱(REST)에서 직접 SELECT/INSERT/UPDATE/DELETE 전부 차단
--    · 아래 SECURITY DEFINER RPC 함수로만 접근 가능
-- ----------------------------------------------------------------------------
create table if not exists public.admin_config (
  id         int primary key default 1 check (id = 1),
  pw_hash    text not null,
  updated_at timestamptz not null default now()
);

alter table public.admin_config enable row level security;
revoke all on table public.admin_config from public, anon, authenticated;

-- 관리자 비밀번호 설정 (↑ 여기의 플레이스홀더를 반드시 다른 비밀번호로 바꿔 실행!)
insert into public.admin_config (id, pw_hash)
values (1, crypt('여기에_별도_관리자_비번_입력', gen_salt('bf')))
on conflict (id) do update
  set pw_hash = excluded.pw_hash,
      updated_at = now();

-- ----------------------------------------------------------------------------
-- 2) 가입자 관리 정보 (팀 · 활성/차단)
--    · auth.users 와 1:1 (계정이 삭제되면 행도 함께 삭제)
--    · RLS ON + 정책 없음 + 권한 회수 → RPC로만 관리
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 2-b) 접속 기기 (관리자 '접속 기기' · 강제 로그아웃)
--    · auth.users 와 1:1이 아니라 한 사용자당 여러 기기 (user_id, device_id) PK
--    · RLS ON + 정책 없음 + 권한 회수 → RPC(register_device · 관리자 RPC)로만 접근
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 3) 내부 헬퍼 — 관리자 비밀번호 검증 (RPC 로 노출하지 않음)
--    · 실패 시 exception → PostgREST 400 { message: '관리자 비밀번호가 맞지 않아요' }
--    · 파일의 플레이스홀더를 바꾸지 않고 실행한 경우도 차단
-- ----------------------------------------------------------------------------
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
  -- (문자열을 일부러 나눠 쓴다: 사용자가 '모든 항목 바꾸기'로 플레이스홀더를 일괄 변경해도
  --  이 안전장치는 플레이스홀더를 그대로 인식한다)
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

-- ----------------------------------------------------------------------------
-- 4) 관리자 RPC 함수 (로그인한 사용자 = authenticated 만 실행 가능)
-- ----------------------------------------------------------------------------

-- 4-1) 비밀번호 확인 → boolean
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

-- 4-2) 가입자 목록 (auth.users + admin_accounts)
--      성공 시: [{ id, name, email, team, active, created_at, last_sign_in_at }, ...]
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

-- 4-3) 가입자 활성/차단 토글 → boolean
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

-- 4-4) 가입자 팀 변경 ('beomil' | 'choryang') → boolean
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

  -- 앱은 로그인 때 user_metadata.team 을 읽으므로 메타데이터도 함께 맞춰 둔다.
  -- (권한 문제로 실패해도 admin_accounts 변경은 그대로 유지)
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

-- 4-5) 관리자 비밀번호 변경 (기존 비번 확인 후 새 해시 저장) → boolean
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

-- ----------------------------------------------------------------------------
-- 4-6) (일반 사용자용) 현재 기기 등록/하트비트 → boolean
--      · auth.uid() 기준으로 자기 기기만 upsert, last_seen = now()
--      · 이미 revoked = true 인 기기면 false 를 반환(강제 로그아웃 신호) · last_seen/label 은 그대로 둔다
--      · v31: p_force_relogin = true (이름+비밀번호로 직접 로그인 성공 직후의 첫 호출에만 앱이 보낸다)
--        → 활성(승인) 계정이면 revoked = false 로 풀고 last_seen/label 을 갱신해 true 반환 · 승인 안 된 계정은 그대로 false
--        → 기본값(false) 인 일반 동기화/하트비트에서는 강제 로그아웃 효력 100% 유지
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 4-7) (관리자) 모든 로그인 기기 목록 → jsonb
--      성공 시: [{ user_id, name, email, device_id, label, last_seen, revoked }, ...]
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 4-8) (관리자) 해당 기기 강제 로그아웃(revoked = true) → boolean
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 5) 실행 권한: 로그인한 사용자(authenticated)만 · 익명(anon)/공개(PUBLIC) 불가
-- ----------------------------------------------------------------------------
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

-- PostgREST 스키마 캐시를 새 함수로 즉시 갱신
notify pgrst, 'reload schema';

-- ============================================================================
-- 참고: 기존 public.waste_state (schema.sql) 의 RLS·정책은 그대로 유지됩니다.
-- ============================================================================
