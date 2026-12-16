-- Households, members and pantry items.

create table public.households (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 1 and 80),
  owner_id uuid not null references auth.users(id),
  created_at timestamptz not null default now()
);

create table public.household_members (
  household_id uuid not null references public.households(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null default 'member' check (role in ('owner', 'member')),
  joined_at timestamptz not null default now(),
  primary key (household_id, user_id)
);

create table public.pantry_items (
  id uuid primary key default gen_random_uuid(),
  household_id uuid not null references public.households(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  quantity numeric not null check (quantity >= 0),
  unit text not null default 'item',
  use_by date,
  note text,
  created_by uuid not null references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index pantry_items_household_created_idx on public.pantry_items (household_id, created_at desc);

-- Security definer so that policies on household_members can call it without recursion.
create function public.is_household_member(h uuid) returns boolean
  language sql stable security definer set search_path = public
as $$
  select exists (
    select 1 from public.household_members m
    where m.household_id = h and m.user_id = auth.uid()
  );
$$;

alter table public.households enable row level security;
alter table public.household_members enable row level security;
alter table public.pantry_items enable row level security;

create policy "members read their households" on public.households
  for select to authenticated using (public.is_household_member(id));

create policy "members read their household members" on public.household_members
  for select to authenticated using (public.is_household_member(household_id));

create policy "owners remove members" on public.household_members
  for delete to authenticated using (
    exists (select 1 from public.households h where h.id = household_id and h.owner_id = auth.uid())
  );

create policy "members read items" on public.pantry_items
  for select to authenticated using (public.is_household_member(household_id));

create policy "members add items" on public.pantry_items
  for insert to authenticated
  with check (public.is_household_member(household_id) and created_by = auth.uid());

create policy "members change items" on public.pantry_items
  for update to authenticated
  using (public.is_household_member(household_id))
  with check (public.is_household_member(household_id));

create policy "members delete items" on public.pantry_items
  for delete to authenticated using (public.is_household_member(household_id));
