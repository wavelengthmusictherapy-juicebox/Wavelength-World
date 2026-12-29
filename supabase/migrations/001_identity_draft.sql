-- Proposed production schema. Review and test in a non-production Supabase project first.
-- No patient or clinical record tables. Roles may be provisioned only by a trusted backend.
create table public.ww_roles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  role text not null check (role in ('player','therapist','admin'))
);
alter table public.ww_roles enable row level security;
revoke all on public.ww_roles from anon, authenticated;
grant select on public.ww_roles to authenticated;
create policy own_role on public.ww_roles for select to authenticated using (user_id = (select auth.uid()));
create table public.ww_avatars (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  nickname text not null check (char_length(nickname) between 1 and 24),
  appearance jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table public.ww_avatars enable row level security;
revoke all on public.ww_avatars from anon, authenticated;
grant select, insert, update, delete on public.ww_avatars to authenticated;
create policy own_avatar_select on public.ww_avatars for select to authenticated using (owner_id = (select auth.uid()));
create policy own_avatar_insert on public.ww_avatars for insert to authenticated with check (owner_id = (select auth.uid()));
create policy own_avatar_update on public.ww_avatars for update to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy own_avatar_delete on public.ww_avatars for delete to authenticated using (owner_id = (select auth.uid()));
