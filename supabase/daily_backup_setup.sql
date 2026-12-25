-- 동구 대형폐기물 수거 — 서버 일일 자동 백업 (v54) 1회성 설정 SQL
-- ============================================================================
-- 사용법
--   1) Supabase Dashboard → SQL Editor → New query 에 이 파일 전체를 붙여넣고 Run (딱 1번만 실행).
--   2) 그러면 매일 오전 08:00 KST(한국 시간) = 전날 23:00 UTC 에 pg_cron 이 public.run_daily_backup() 을 자동 실행해
--      지금 동기화 중인 팀 공용 데이터(public.team_state — 범일 w.* · 초량 t2.*) 전체를 스냅샷으로 저장합니다.
--      · pg_cron 스케줄: '0 23 * * *' (UTC) = 매일 08:00 KST · 작업 이름 donggu_daily_backup_08kst
--      · 보관 기간: 14일 — backup_date < (오늘 KST 날짜 - 14) 인 오래된 서버 백업은 자동 삭제됩니다.
--      · 같은 날 다시 실행하면(on conflict backup_date) 그날 백업을 최신 내용으로 덮어씁니다.
--   3) 앱에서는 설정 → 🔒 관리자 → 설정 · 백업 → '자동 백업 복구' 의 [서버] 목록 · [복구] · [지금 백업] 으로 사용합니다.
--      (SQL 을 실행하기 전에는 앱에 "서버 자동 백업 준비 전 (SQL 1회 실행 필요)" 한 줄만 조용히 표시되고,
--       내 폰 자동 백업은 그대로 100% 동작합니다.)
--   4) 이 파일은 여러 번 실행해도 안전합니다(멱등 · create table if not exists / create or replace function).
--   5) 백업 대상 테이블 public.team_state 와 헬퍼 is_approved_user() 는 supabase/team_share_setup.sql 에서 만듭니다.
--   6) 이 파일에는 비밀번호·개인정보가 없습니다. 실제 데이터(payload)는 실행 후 DB 안에만 저장됩니다.
-- ============================================================================

create extension if not exists pg_cron;   -- 매일 자동 실행 스케줄러 (Supabase Database → Extensions 에서도 켤 수 있음)
set search_path = public, extensions, pg_catalog;

-- ----------------------------------------------------------------------------
-- 1) 일일 백업 저장 테이블 — 날짜당 1행 (payload = 범일 w.* + 초량 t2.* 전체 jsonb)
--    · RLS ON + 정책 없음 + 권한 회수 → 앱(REST)에서 직접 SELECT/INSERT/UPDATE/DELETE 불가
--    · 아래 SECURITY DEFINER RPC (list_daily_backups · get_daily_backup · run_daily_backup) 로만 접근
-- ----------------------------------------------------------------------------
create table if not exists public.daily_backups (
  backup_date    date primary key,
  created_at     timestamptz not null default now(),
  beomil_count   int not null default 0,
  choryang_count int not null default 0,
  payload        jsonb not null default '{}'::jsonb,
  note           text
);

alter table public.daily_backups enable row level security;
revoke all on table public.daily_backups from public, anon, authenticated;

create index if not exists daily_backups_backup_date_idx on public.daily_backups (backup_date desc);

-- ----------------------------------------------------------------------------
-- 2) public.run_daily_backup(p_note text default null)
--    현재 동기화 테이블(public.team_state)의 전체 데이터를 jsonb 로 스냅샷 저장
--    (on conflict (backup_date) do update) + backup_date < 오늘 KST - 14 인 오래된 백업 자동 삭제
--    · pg_cron 에서 호출할 때(auth.uid() null)는 그대로 실행
--    · 앱 [지금 백업]에서 RPC 로 호출할 때(auth.uid() 있음)는 승인된 사용자만 허용
-- ----------------------------------------------------------------------------
create or replace function public.run_daily_backup(p_note text default null)
returns jsonb
language plpgsql
security definer
set search_path = public, extensions, pg_catalog
as $$
declare
  v_day       date := (now() at time zone 'Asia/Seoul')::date;
  v_payload   jsonb := '{}'::jsonb;
  v_beomil    int := 0;
  v_choryang  int := 0;
  v_note      text;
begin
  if auth.uid() is not null and not public.is_approved_user() then
    raise exception '승인된 사용자만 백업할 수 있어요' using errcode = 'P0001';
  end if;

  if to_regclass('public.team_state') is null then
    raise exception '먼저 team_share_setup.sql을 실행해 주세요 (public.team_state 없음)' using errcode = 'P0001';
  end if;

  select coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb)
    into v_payload
    from public.team_state t
    cross join lateral jsonb_each(t.state) e
   where t.team in ('beomil', 'choryang');

  select count(*) filter (where e.key like 'w.%'),
         count(*) filter (where e.key like 't2.%')
    into v_beomil, v_choryang
    from public.team_state t
    cross join lateral jsonb_each(t.state) e
   where t.team in ('beomil', 'choryang');

  v_note := coalesce(nullif(btrim(coalesce(p_note, '')), ''), '자동 일일 백업');

  insert into public.daily_backups (backup_date, created_at, beomil_count, choryang_count, payload, note)
  values (v_day, now(), v_beomil, v_choryang, v_payload, v_note)
  on conflict (backup_date) do update
    set created_at     = excluded.created_at,
        beomil_count   = excluded.beomil_count,
        choryang_count = excluded.choryang_count,
        payload        = excluded.payload,
        note           = excluded.note;

  -- 14일 지난 서버 백업 자동 삭제
  delete from public.daily_backups
   where backup_date < (now() at time zone 'Asia/Seoul')::date - 14;

  return jsonb_build_object(
    'ok', true,
    'backup_date', v_day,
    'beomil_count', v_beomil,
    'choryang_count', v_choryang
  );
end;
$$;

-- ----------------------------------------------------------------------------
-- 3) public.list_daily_backups() — 목록용(가볍게 payload 제외 · 메타만 · 날짜 내림차순)
-- ----------------------------------------------------------------------------
create or replace function public.list_daily_backups()
returns table (
  backup_date    date,
  created_at     timestamptz,
  beomil_count   int,
  choryang_count int,
  note           text
)
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select b.backup_date, b.created_at, b.beomil_count, b.choryang_count, b.note
    from public.daily_backups b
   where public.is_approved_user()
   order by b.backup_date desc
   limit 60;
$$;

-- ----------------------------------------------------------------------------
-- 4) public.get_daily_backup(p_date date) — 특정 날짜 백업 1건(복구용 · payload 포함)
-- ----------------------------------------------------------------------------
create or replace function public.get_daily_backup(p_date date)
returns jsonb
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select case
    when public.is_approved_user() then
      (select jsonb_build_object(
                'backup_date', b.backup_date,
                'created_at', b.created_at,
                'beomil_count', b.beomil_count,
                'choryang_count', b.choryang_count,
                'note', b.note,
                'payload', b.payload
              )
         from public.daily_backups b
        where b.backup_date = p_date)
    else null
  end;
$$;

-- ----------------------------------------------------------------------------
-- 5) 권한 — 익명(anon) 불가 · 승인된 로그인 사용자(authenticated)만 RPC 실행
-- ----------------------------------------------------------------------------
revoke all on function public.run_daily_backup(text) from public, anon;
revoke all on function public.list_daily_backups() from public, anon;
revoke all on function public.get_daily_backup(date) from public, anon;
grant execute on function public.run_daily_backup(text) to authenticated;
grant execute on function public.list_daily_backups() to authenticated;
grant execute on function public.get_daily_backup(date) to authenticated;

-- ----------------------------------------------------------------------------
-- 6) pg_cron 스케줄 — 매일 오전 08:00 KST = 전날 23:00 UTC 이므로 UTC 기준 '0 23 * * *'
--    · 중복 등록 방지: 같은 이름(donggu_daily_backup_08kst) 작업을 먼저 unschedule 한 뒤 다시 등록
-- ----------------------------------------------------------------------------
do $v54$
begin
  begin
    perform cron.unschedule('donggu_daily_backup_08kst');
  exception when others then
    null; -- 아직 등록된 작업이 없으면 무시
  end;
  perform cron.schedule('donggu_daily_backup_08kst', '0 23 * * *', $$select public.run_daily_backup();$$);
end;
$v54$;

notify pgrst, 'reload schema';
