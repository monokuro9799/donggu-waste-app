create extension if not exists pgcrypto;
set search_path = public, extensions, pg_catalog;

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

revoke all on function public.register_device(text, text, boolean) from public, anon, authenticated;
grant execute on function public.register_device(text, text, boolean) to authenticated;

notify pgrst, 'reload schema';
