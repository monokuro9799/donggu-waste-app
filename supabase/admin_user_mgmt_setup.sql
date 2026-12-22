create extension if not exists pgcrypto;
set search_path = public, extensions, pg_catalog;

create or replace function public.admin_reset_user_password(p_pw text, p_user_id uuid, p_new_pw text)
returns boolean
language plpgsql
security definer
set search_path = public, auth, extensions
as $$
declare
  v_count integer := 0;
begin
  begin
    perform public.admin_pw_ok(p_pw);
  exception when others then
    raise exception 'invalid_admin_password' using errcode = 'P0001';
  end;
  if p_new_pw is null or length(p_new_pw) < 6 then
    raise exception 'password_too_short' using errcode = 'P0001';
  end if;
  if p_user_id is null then
    raise exception 'user_not_found' using errcode = 'P0001';
  end if;
  update auth.users
     set encrypted_password = extensions.crypt(p_new_pw, extensions.gen_salt('bf')),
         updated_at = now()
   where id = p_user_id;
  get diagnostics v_count = row_count;
  if v_count = 0 then
    raise exception 'user_not_found' using errcode = 'P0001';
  end if;
  return true;
end;
$$;

create or replace function public.admin_delete_user(p_pw text, p_user_id uuid)
returns boolean
language plpgsql
security definer
set search_path = public, auth, extensions
as $$
declare
  v_count integer := 0;
  v_uid uuid := auth.uid();
begin
  begin
    perform public.admin_pw_ok(p_pw);
  exception when others then
    raise exception 'invalid_admin_password' using errcode = 'P0001';
  end;
  if p_user_id is null then
    raise exception 'user_not_found' using errcode = 'P0001';
  end if;
  if v_uid is not null and p_user_id = v_uid then
    raise exception 'cannot_delete_self' using errcode = 'P0001';
  end if;
  if to_regclass('public.app_devices') is not null then
    execute 'delete from public.app_devices where user_id = $1' using p_user_id;
  end if;
  if to_regclass('public.admin_accounts') is not null then
    execute 'delete from public.admin_accounts where user_id = $1' using p_user_id;
  end if;
  if to_regclass('public.waste_state') is not null then
    execute 'delete from public.waste_state where user_id = $1' using p_user_id;
  end if;
  delete from auth.users where id = p_user_id;
  get diagnostics v_count = row_count;
  if v_count = 0 then
    raise exception 'user_not_found' using errcode = 'P0001';
  end if;
  return true;
end;
$$;

revoke all on function public.admin_reset_user_password(text, uuid, text) from public, anon, authenticated;
revoke all on function public.admin_delete_user(text, uuid) from public, anon, authenticated;
grant execute on function public.admin_reset_user_password(text, uuid, text) to authenticated;
grant execute on function public.admin_delete_user(text, uuid) to authenticated;
notify pgrst, 'reload schema';
