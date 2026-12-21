-- Additive: no existing tables or policies are changed.
begin;
create table if not exists public.membership_grants (
  user_id uuid primary key references auth.users(id) on delete cascade,
  plan varchar(16) not null check (plan in ('pro','pro_plus')),
  expires_at timestamptz not null,
  granted_by uuid not null,
  updated_at timestamptz not null
);
create table if not exists public.membership_usage (
  user_id uuid not null references auth.users(id) on delete cascade,
  metric varchar(24) not null check (metric in ('ai_day','email_day','email_month')),
  period varchar(10) not null,
  used integer not null check (used >= 0),
  primary key (user_id,metric,period)
);
alter table public.membership_grants enable row level security;
alter table public.membership_usage enable row level security;
revoke all on public.membership_grants, public.membership_usage from public, anon, authenticated;
commit;
