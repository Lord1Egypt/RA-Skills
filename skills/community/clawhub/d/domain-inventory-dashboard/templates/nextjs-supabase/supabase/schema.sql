-- Domain inventory schema for Supabase (Postgres). Run in the SQL editor or as a migration.
-- Tags (brand, purpose, status) live on domains and are edited by people.
-- Health lives on health_snapshots and is written by syncs only.

create extension if not exists pgcrypto;

-- Agency mode: clients sit above brands. Leave client_id null if you run your own brands only.
create table if not exists clients (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  created_at timestamptz not null default now()
);

create table if not exists brands (
  id uuid primary key default gen_random_uuid(),
  client_id uuid references clients(id) on delete restrict,
  name text not null,
  color text,
  main_site text,
  physical_address text,         -- compliance: postal address in the footer
  unsubscribe_method text,       -- compliance: one_click_header, link_footer, reply_stop
  send_regions text[],           -- compliance: regions this brand sends to
  created_at timestamptz not null default now()
);
-- A brand name is unique within its client (or among your own brands when client_id is null),
-- so two agency clients can each have a "Brand A".
alter table brands drop constraint if exists brands_name_key;
create unique index if not exists brands_client_name on brands (coalesce(client_id, '00000000-0000-0000-0000-000000000000'::uuid), name);

create table if not exists domains (
  id uuid primary key default gen_random_uuid(),
  domain text not null unique check (domain = lower(domain)),
  brand_id uuid references brands(id) on delete restrict,
  purpose text not null check (purpose in ('cold_outbound','warmup_only','newsletter','brand_redirect')),
  status text not null check (status in ('active','resting','set_aside','retired')),
  status_since date,
  provider text,
  inboxes int,
  registrar text,
  registrar_account text,        -- which login holds the domain
  two_factor_holder text,        -- who holds the two step login
  registered_on date,
  renews_on date,
  auto_renew boolean,
  yearly_cost numeric(10,2),
  rest_until date,               -- required when status is resting, so overdue rests show up
  next_action text,
  notes text,
  updated_at timestamptz not null default now(),
  constraint resting_needs_end_date check (status <> 'resting' or rest_until is not null)
);

create table if not exists domain_status_history (
  id bigserial primary key,
  domain_id uuid not null references domains(id) on delete cascade,
  from_status text,
  to_status text not null,
  changed_at timestamptz not null default now(),
  changed_by text default current_user,
  reason text
);

create table if not exists health_snapshots (
  id bigserial primary key,
  domain text not null,
  source text not null,
  checked_at timestamptz not null default now(),
  inboxes int,
  sent_7d int,
  bounce_rate_7d numeric,
  spam_rate_7d numeric,
  warmup_score numeric,
  blocklists text[] not null default '{}',
  dns jsonb not null default '{}',
  errors text[] not null default '{}'
);
create index if not exists health_snapshots_domain_time on health_snapshots (domain, checked_at desc);

create table if not exists alerts (
  id bigserial primary key,
  domain text not null,
  kind text not null,            -- spam_over_limit, blocklisted, rest_overdue, renews_soon, dns_missing
  message text not null,
  created_at timestamptz not null default now(),
  sent_at timestamptz,
  resolved_at timestamptz
);

-- Status history: every status change writes a row and stamps status_since.
create or replace function log_status_change() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' or new.status is distinct from old.status then
    insert into domain_status_history (domain_id, from_status, to_status)
    values (new.id, case when tg_op = 'UPDATE' then old.status end, new.status);
    if tg_op = 'UPDATE' or new.status_since is null then
      new.status_since := current_date;
    end if;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists domains_status_change on domains;
create trigger domains_status_change before insert or update on domains
  for each row execute function log_status_change();

-- The page reads this view: tags plus the newest health reading per domain.
-- Inboxes and spam rate come from the sending tool rows; blocklists from any source.
create or replace view domain_inventory with (security_invoker = true) as
select d.domain, c.name as client, b.name as brand, b.color as brand_color,
       d.purpose, d.status, d.status_since, d.provider,
       coalesce(h.inboxes, d.inboxes) as inboxes, h.spam_rate_7d,
       coalesce(bl.blocklists, '{}') as blocklists,
       d.renews_on, d.rest_until, d.auto_renew, d.yearly_cost,
       case when d.status = 'resting' and d.rest_until < current_date then 'Rest overdue'
            else d.next_action end as next_action
from domains d
left join brands b on b.id = d.brand_id
left join clients c on c.id = b.client_id
left join lateral (select inboxes, spam_rate_7d from health_snapshots s
                   where s.domain = d.domain and s.source <> 'dns_check'
                   order by checked_at desc limit 1) h on true
left join lateral (select blocklists from health_snapshots s
                   where s.domain = d.domain and s.source in ('dns_check','mcp')
                   order by checked_at desc limit 1) bl on true;

-- Row level security. Pages read with the signed in user's session, so these policies
-- decide what each login sees. Only the import and sync routes use the service role key.
-- Every statement below can run again safely.
alter table clients enable row level security;
alter table brands enable row level security;
alter table domains enable row level security;
alter table domain_status_history enable row level security;
alter table health_snapshots enable row level security;
alter table alerts enable row level security;

-- Team logins see every client, brand, and domain and may edit domain tags.
create table if not exists team_members (
  user_id uuid primary key references auth.users(id) on delete cascade,
  added_at timestamptz not null default now()
);
alter table team_members enable row level security;

-- Agency mode, read only client login. Map each client user to a client.
create table if not exists client_users (
  user_id uuid primary key references auth.users(id) on delete cascade,
  client_id uuid not null references clients(id) on delete cascade
);
alter table client_users enable row level security;

-- security definer so the policies can check membership without recursion.
create or replace function is_team() returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from team_members where user_id = auth.uid())
$$;
create or replace function my_client_ids() returns setof uuid language sql stable security definer set search_path = public as $$
  select client_id from client_users where user_id = auth.uid()
$$;

drop policy if exists team_members_self on team_members;
create policy team_members_self on team_members for select to authenticated using (user_id = auth.uid());
drop policy if exists client_users_self on client_users;
create policy client_users_self on client_users for select to authenticated using (user_id = auth.uid() or is_team());

drop policy if exists clients_read on clients;
create policy clients_read on clients for select to authenticated
  using (is_team() or id in (select my_client_ids()));
drop policy if exists brands_read on brands;
create policy brands_read on brands for select to authenticated
  using (is_team() or client_id in (select my_client_ids()));
drop policy if exists domains_read on domains;
create policy domains_read on domains for select to authenticated
  using (is_team() or brand_id in (select b.id from brands b where b.client_id in (select my_client_ids())));
drop policy if exists domains_team_update on domains;
create policy domains_team_update on domains for update to authenticated using (is_team()) with check (is_team());
drop policy if exists history_read on domain_status_history;
create policy history_read on domain_status_history for select to authenticated
  using (domain_id in (select id from domains));
drop policy if exists health_read on health_snapshots;
create policy health_read on health_snapshots for select to authenticated
  using (domain in (select domain from domains));
drop policy if exists alerts_team_read on alerts;
create policy alerts_team_read on alerts for select to authenticated using (is_team());

-- Old policy names from the first version of this file.
drop policy if exists clients_read_own on clients;
drop policy if exists brands_read_own on brands;
drop policy if exists domains_read_own on domains;
drop policy if exists history_read_own on domain_status_history;
drop policy if exists health_read_own on health_snapshots;

-- Client logins have select policies only, so they cannot write anything.
-- Add a login: invite the user in Supabase Auth, then
--   insert into team_members (user_id) values ('<auth user id>');
--   insert into client_users (user_id, client_id) values ('<auth user id>', '<client id>');
