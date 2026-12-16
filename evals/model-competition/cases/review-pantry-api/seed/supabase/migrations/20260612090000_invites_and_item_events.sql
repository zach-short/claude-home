-- PR 42: household invites, item history and the last editor of an item.

create table public.household_invites (
  id uuid primary key default gen_random_uuid(),
  household_id uuid not null references public.households(id) on delete cascade,
  email text not null check (position('@' in email) > 1),
  token text not null unique,
  invited_by uuid not null references auth.users(id),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '7 days',
  accepted_at timestamptz,
  accepted_by uuid references auth.users(id)
);

create index household_invites_household_idx on public.household_invites (household_id);

alter table public.household_invites enable row level security;

create policy "members read their household invites" on public.household_invites
  for select to authenticated using (public.is_household_member(household_id));

create policy "members create invites" on public.household_invites
  for insert to authenticated
  with check (public.is_household_member(household_id) and invited_by = auth.uid());

create table public.item_events (
  id bigint generated always as identity primary key,
  household_id uuid not null references public.households(id) on delete cascade,
  item_id uuid not null,
  actor_id uuid not null references auth.users(id),
  action text not null check (action in ('created', 'updated', 'deleted')),
  created_at timestamptz not null default now()
);

create index item_events_household_created_idx on public.item_events (household_id, created_at desc);

alter table public.item_events enable row level security;

create policy "members read item history" on public.item_events
  for select to authenticated using (auth.uid() is not null);

create policy "members record item history" on public.item_events
  for insert to authenticated
  with check (public.is_household_member(household_id) and actor_id = auth.uid());

-- Who changed an item last, shown on the item card.
alter table public.pantry_items
  add column updated_by uuid not null references auth.users(id);
