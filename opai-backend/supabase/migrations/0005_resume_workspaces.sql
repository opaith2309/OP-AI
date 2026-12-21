-- Resume Lab. Apply after previous migrations in Supabase SQL Editor.
begin;
create table if not exists public.resume_workspaces (
  user_id uuid primary key references auth.users(id) on delete cascade,
  revision integer not null default 1 check (revision >= 1),
  data jsonb not null,
  versions jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.resume_workspaces enable row level security;
revoke all on public.resume_workspaces from anon;
grant select, insert, update, delete on public.resume_workspaces to authenticated;
drop policy if exists "own resume workspace" on public.resume_workspaces;
create policy "own resume workspace" on public.resume_workspaces for all to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

commit;
