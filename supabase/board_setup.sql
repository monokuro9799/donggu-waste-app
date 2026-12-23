create extension if not exists pgcrypto;
set search_path = public, extensions, pg_catalog;

create table if not exists public.board_posts (
  id             uuid primary key default gen_random_uuid(),
  author_id      uuid not null,
  author_name    text not null,
  author_team    text,
  is_notice      boolean not null default false,
  allow_comments boolean not null default true,
  title          text not null,
  body           text not null,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now()
);

create table if not exists public.board_comments (
  id          uuid primary key default gen_random_uuid(),
  post_id     uuid not null references public.board_posts (id) on delete cascade,
  author_id   uuid not null,
  author_name text not null,
  author_team text,
  body        text not null,
  created_at  timestamptz not null default now()
);

create table if not exists public.board_reads (
  user_id uuid not null,
  post_id uuid not null references public.board_posts (id) on delete cascade,
  read_at timestamptz not null default now(),
  primary key (user_id, post_id)
);

create table if not exists public.board_admins (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  created_at timestamptz not null default now()
);

create index if not exists board_posts_created_at_idx on public.board_posts (created_at desc);
create index if not exists board_comments_post_id_idx on public.board_comments (post_id);
create index if not exists board_reads_post_id_idx on public.board_reads (post_id);

create or replace function public.board_is_admin()
returns boolean
language sql
stable
security definer
set search_path = public, extensions, pg_catalog
as $$
  select public.is_approved_user()
     and exists (
       select 1
         from public.board_admins a
        where a.user_id = auth.uid()
     );
$$;

insert into public.board_admins (user_id)
select a.user_id
  from public.admin_accounts a
 where a.active = true
 order by a.created_at asc nulls last, a.user_id asc
 limit 1
on conflict (user_id) do nothing;

alter table public.board_posts enable row level security;
alter table public.board_comments enable row level security;
alter table public.board_reads enable row level security;
alter table public.board_admins enable row level security;

revoke all on table public.board_posts from public, anon;
revoke all on table public.board_comments from public, anon;
revoke all on table public.board_reads from public, anon;
revoke all on table public.board_admins from public, anon, authenticated;

grant select, insert, update, delete on table public.board_posts to authenticated;
grant select, insert, update, delete on table public.board_comments to authenticated;
grant select, insert, delete on table public.board_reads to authenticated;

drop policy if exists "board_posts_select_approved" on public.board_posts;
create policy "board_posts_select_approved" on public.board_posts
  for select
  to authenticated
  using (public.is_approved_user());

drop policy if exists "board_posts_insert_approved" on public.board_posts;
create policy "board_posts_insert_approved" on public.board_posts
  for insert
  to authenticated
  with check (
    public.is_approved_user()
    and author_id = auth.uid()
    and (is_notice = false or public.board_is_admin())
  );

drop policy if exists "board_posts_update_own_or_admin" on public.board_posts;
create policy "board_posts_update_own_or_admin" on public.board_posts
  for update
  to authenticated
  using (
    public.is_approved_user()
    and (author_id = auth.uid() or public.board_is_admin())
  )
  with check (
    public.is_approved_user()
    and (author_id = auth.uid() or public.board_is_admin())
    and (is_notice = false or public.board_is_admin())
  );

drop policy if exists "board_posts_delete_own_or_admin" on public.board_posts;
create policy "board_posts_delete_own_or_admin" on public.board_posts
  for delete
  to authenticated
  using (
    public.is_approved_user()
    and (author_id = auth.uid() or public.board_is_admin())
  );

drop policy if exists "board_comments_select_approved" on public.board_comments;
create policy "board_comments_select_approved" on public.board_comments
  for select
  to authenticated
  using (public.is_approved_user());

drop policy if exists "board_comments_insert_approved" on public.board_comments;
create policy "board_comments_insert_approved" on public.board_comments
  for insert
  to authenticated
  with check (
    public.is_approved_user()
    and author_id = auth.uid()
    and exists (
      select 1
        from public.board_posts p
       where p.id = board_comments.post_id
         and (p.is_notice = false or p.allow_comments = true)
    )
  );

drop policy if exists "board_comments_delete_own_or_admin" on public.board_comments;
create policy "board_comments_delete_own_or_admin" on public.board_comments
  for delete
  to authenticated
  using (
    public.is_approved_user()
    and (author_id = auth.uid() or public.board_is_admin())
  );

drop policy if exists "board_reads_select_own" on public.board_reads;
create policy "board_reads_select_own" on public.board_reads
  for select
  to authenticated
  using (user_id = auth.uid());

drop policy if exists "board_reads_insert_own" on public.board_reads;
create policy "board_reads_insert_own" on public.board_reads
  for insert
  to authenticated
  with check (user_id = auth.uid());

drop policy if exists "board_reads_delete_own" on public.board_reads;
create policy "board_reads_delete_own" on public.board_reads
  for delete
  to authenticated
  using (user_id = auth.uid());

revoke all on function public.board_is_admin() from public, anon;
grant execute on function public.board_is_admin() to authenticated;

notify pgrst, 'reload schema';
