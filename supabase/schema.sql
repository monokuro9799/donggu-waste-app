-- 동구 대형폐기물 수거 — Supabase 클라우드 동기화 스키마 (선택 기능)
-- 사용법: Supabase Dashboard → SQL Editor → New query 에 이 파일 전체를 붙여넣고 Run (한 번만 실행)
--
--  · public.waste_state : 로그인한 사용자 1명당 1행
--      user_id    — auth.users(id) 참조 (계정이 지워지면 행도 함께 삭제)
--      data       — 앱의 localStorage 데이터 JSON (범일팀 w.* · 초량팀 t2.*, w.cfg.*·w.sync.* 는 클라우드에 올라가지 않음)
--      updated_at — 마지막 동기화 시각

create table if not exists public.waste_state (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  data       jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- Row Level Security(RLS) 필수 활성화 — 본인 행만 읽고 쓸 수 있게 제한
alter table public.waste_state enable row level security;

-- 로그인한 사용자(authenticated)만 테이블 접근, 익명(anon) 역할은 접근 불가
revoke all on table public.waste_state from anon;
grant select, insert, update, delete on table public.waste_state to authenticated;

-- 본인(auth.uid() = user_id) 행만 SELECT / INSERT / UPDATE / DELETE 가능
drop policy if exists "waste_state_select_own" on public.waste_state;
create policy "waste_state_select_own" on public.waste_state
  for select
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "waste_state_insert_own" on public.waste_state;
create policy "waste_state_insert_own" on public.waste_state
  for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "waste_state_update_own" on public.waste_state;
create policy "waste_state_update_own" on public.waste_state
  for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "waste_state_delete_own" on public.waste_state;
create policy "waste_state_delete_own" on public.waste_state
  for delete
  to authenticated
  using (auth.uid() = user_id);
