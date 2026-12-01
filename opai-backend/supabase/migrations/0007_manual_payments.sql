begin;
create table if not exists public.manual_payments (
 id uuid primary key,
 user_id uuid references auth.users(id) on delete set null,
 plan varchar(16) not null check (plan in ('pro','pro_plus')),
 amount_inr integer not null check (amount_inr > 0),
 payee varchar(150) not null,
 payee_name varchar(150) not null,
 status varchar(16) not null check (status in ('created','pending','approved','rejected')),
 reference varchar(32),
 verified_reference varchar(32) unique,
 created_at timestamptz not null,
 submitted_at timestamptz,
 reviewed_at timestamptz,
 reviewed_by uuid,
 note varchar(400),
 access_until timestamptz
);
create index if not exists ix_manual_payments_user_id on public.manual_payments(user_id);
create index if not exists ix_manual_payments_status on public.manual_payments(status);
alter table public.manual_payments enable row level security;
revoke all on public.manual_payments from public, anon, authenticated;
commit;
