begin;
create table if not exists public.student_passports (
 user_id uuid primary key references auth.users(id) on delete cascade,
 draft jsonb not null,
 revision integer not null default 1 check (revision > 0),
 handle varchar(40) unique check (handle ~ '^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$'),
 published jsonb,
 updated_at timestamptz not null default now()
);
alter table public.student_passports enable row level security;
revoke all on public.student_passports from public, anon, authenticated;
commit;
