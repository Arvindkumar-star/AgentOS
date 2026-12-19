-- =============================================================================
-- AgentOS — Initial Multi-Tenant Schema, RBAC, RLS, and Storage Policies
-- Run this script in the Supabase Dashboard -> SQL Editor
-- =============================================================================

-- Enable UUID generation
create extension if not exists "pgcrypto";

-- -----------------------------------------------------------------------------
-- 1. Enums / Domain Types
-- -----------------------------------------------------------------------------
do $$ begin
  create type public.org_role as enum ('super_admin', 'admin', 'member');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.document_status as enum ('pending', 'processing', 'indexed', 'failed');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.task_status as enum ('pending', 'planning', 'running', 'awaiting_approval', 'completed', 'failed', 'cancelled');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.approval_status as enum ('pending', 'approved', 'rejected');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.agent_name as enum ('supervisor', 'research', 'data_analyst', 'report');
exception when duplicate_object then null; end $$;

-- -----------------------------------------------------------------------------
-- 2. Updated-at Trigger Helper
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = timezone('utc', now());
  return new;
end;
$$;

-- -----------------------------------------------------------------------------
-- 3. Core Tables
-- -----------------------------------------------------------------------------

-- Organizations (tenants)
create table if not exists public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(trim(name)) >= 2),
  slug text not null unique check (slug ~ '^[a-z0-9-]+$'),
  settings jsonb not null default '{"default_currency": "INR", "require_approval_for_emails": true}'::jsonb,
  agent_config jsonb not null default '{
    "supervisor": {"enabled": true, "tools": ["plan_task", "delegate", "validate"]},
    "research": {"enabled": true, "tools": ["document_search", "vector_retriever", "keyword_search", "reranker", "citation_generator"]},
    "data_analyst": {"enabled": true, "tools": ["read_csv", "read_excel", "execute_sql", "calculate_statistics", "detect_anomalies", "generate_charts"]},
    "report": {"enabled": true, "tools": ["create_report", "format_citations"]}
  }'::jsonb,
  created_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Application user profiles (mirrors auth.users; NEVER stores admin privilege)
create table if not exists public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  full_name text not null default '',
  avatar_url text,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- User <-> Organization memberships and RBAC roles
-- A user can belong to multiple organizations with different roles in each.
create table if not exists public.organization_members (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  role public.org_role not null default 'member',
  invited_by uuid references public.users(id) on delete set null,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now()),
  unique (organization_id, user_id)
);

-- Uploaded company documents (metadata + Supabase Storage path + pgvector sync status)
create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  uploaded_by uuid references public.users(id) on delete set null,
  title text not null,
  filename text not null,
  storage_path text not null,
  mime_type text not null default 'application/pdf',
  file_size_bytes bigint not null default 0 check (file_size_bytes >= 0),
  department text not null default 'General',
  category text not null default 'Policy',
  status public.document_status not null default 'pending',
  chunk_count integer not null default 0 check (chunk_count >= 0),
  error_message text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Chat conversations
create table if not exists public.conversations (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  title text not null default 'New Workforce Session',
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Messages inside conversations
create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  sender_type text not null check (sender_type in ('user', 'agent', 'system')),
  agent_name public.agent_name,
  content text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now())
);

-- Assigned business tasks / multi-agent workflows
create table if not exists public.tasks (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  conversation_id uuid references public.conversations(id) on delete set null,
  created_by uuid references public.users(id) on delete set null,
  user_query text not null,
  status public.task_status not null default 'pending',
  task_plan jsonb not null default '[]'::jsonb,
  selected_agents text[] not null default '{}',
  final_response text,
  error_message text,
  langgraph_thread_id text,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Individual agent execution records
create table if not exists public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  task_id uuid not null references public.tasks(id) on delete cascade,
  agent_name public.agent_name not null,
  status public.task_status not null default 'pending',
  input_payload jsonb not null default '{}'::jsonb,
  output_payload jsonb not null default '{}'::jsonb,
  duration_ms integer check (duration_ms is null or duration_ms >= 0),
  token_usage jsonb not null default '{}'::jsonb,
  error_message text,
  started_at timestamptz,
  completed_at timestamptz,
  created_at timestamptz not null default timezone('utc', now())
);

-- Human-in-the-loop approval requests
create table if not exists public.approvals (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  task_id uuid not null references public.tasks(id) on delete cascade,
  requested_by_agent public.agent_name not null default 'supervisor',
  action_type text not null,
  description text not null,
  payload jsonb not null default '{}'::jsonb,
  status public.approval_status not null default 'pending',
  decided_by uuid references public.users(id) on delete set null,
  decision_note text,
  decided_at timestamptz,
  created_at timestamptz not null default timezone('utc', now())
);

-- Generated structured business reports
create table if not exists public.reports (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  task_id uuid references public.tasks(id) on delete set null,
  created_by uuid references public.users(id) on delete set null,
  title text not null,
  summary text not null default '',
  sections jsonb not null default '[]'::jsonb,
  citations jsonb not null default '[]'::jsonb,
  format text not null default 'structured_json',
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Persistent organizational / user long-term memories
create table if not exists public.memories (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid references public.users(id) on delete cascade,
  scope text not null check (scope in ('organization', 'user')),
  memory_key text not null,
  content text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now()),
  updated_at timestamptz not null default timezone('utc', now())
);

-- Security & administrative audit logs
create table if not exists public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  actor_user_id uuid references public.users(id) on delete set null,
  action text not null,
  resource_type text not null,
  resource_id text,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default timezone('utc', now())
);

-- -----------------------------------------------------------------------------
-- 4. Indexes
-- -----------------------------------------------------------------------------
create index if not exists idx_org_members_user on public.organization_members(user_id);
create index if not exists idx_org_members_org on public.organization_members(organization_id);
create index if not exists idx_documents_org_dept on public.documents(organization_id, department);
create index if not exists idx_documents_org_status on public.documents(organization_id, status);
create index if not exists idx_conversations_org_user on public.conversations(organization_id, user_id);
create index if not exists idx_messages_conversation on public.messages(conversation_id, created_at);
create index if not exists idx_tasks_org_status on public.tasks(organization_id, status);
create index if not exists idx_agent_runs_task on public.agent_runs(task_id);
create index if not exists idx_agent_runs_org on public.agent_runs(organization_id, created_at desc);
create index if not exists idx_approvals_org_status on public.approvals(organization_id, status);
create index if not exists idx_reports_org_created on public.reports(organization_id, created_at desc);
create index if not exists idx_memories_org_scope on public.memories(organization_id, scope);
create index if not exists idx_audit_logs_org_created on public.audit_logs(organization_id, created_at desc);

-- -----------------------------------------------------------------------------
-- 5. Updated-at Triggers
-- -----------------------------------------------------------------------------
drop trigger if exists trg_organizations_updated_at on public.organizations;
create trigger trg_organizations_updated_at before update on public.organizations
  for each row execute function public.set_updated_at();

drop trigger if exists trg_users_updated_at on public.users;
create trigger trg_users_updated_at before update on public.users
  for each row execute function public.set_updated_at();

drop trigger if exists trg_org_members_updated_at on public.organization_members;
create trigger trg_org_members_updated_at before update on public.organization_members
  for each row execute function public.set_updated_at();

drop trigger if exists trg_documents_updated_at on public.documents;
create trigger trg_documents_updated_at before update on public.documents
  for each row execute function public.set_updated_at();

drop trigger if exists trg_conversations_updated_at on public.conversations;
create trigger trg_conversations_updated_at before update on public.conversations
  for each row execute function public.set_updated_at();

drop trigger if exists trg_tasks_updated_at on public.tasks;
create trigger trg_tasks_updated_at before update on public.tasks
  for each row execute function public.set_updated_at();

drop trigger if exists trg_reports_updated_at on public.reports;
create trigger trg_reports_updated_at before update on public.reports
  for each row execute function public.set_updated_at();

drop trigger if exists trg_memories_updated_at on public.memories;
create trigger trg_memories_updated_at before update on public.memories
  for each row execute function public.set_updated_at();

-- -----------------------------------------------------------------------------
-- 6. Sync auth.users -> public.users (never grants admin role)
-- -----------------------------------------------------------------------------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.users (id, email, full_name)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data ->> 'full_name', split_part(new.email, '@', 1))
  )
  on conflict (id) do update set email = excluded.email;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- -----------------------------------------------------------------------------
-- 7. Security Helper Functions for RLS (tenant isolation + RBAC)
-- -----------------------------------------------------------------------------
create or replace function public.get_org_role(target_org_id uuid)
returns public.org_role
language sql
stable
security definer
set search_path = public
as $$
  select role
  from public.organization_members
  where organization_id = target_org_id
    and user_id = auth.uid()
  limit 1;
$$;

create or replace function public.is_org_member(target_org_id uuid)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_members
    where organization_id = target_org_id
      and user_id = auth.uid()
  );
$$;

create or replace function public.has_org_role(target_org_id uuid, allowed_roles public.org_role[])
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_members
    where organization_id = target_org_id
      and user_id = auth.uid()
      and role = any(allowed_roles)
  );
$$;

-- Trusted organization creation RPC: creator atomically becomes super_admin
create or replace function public.create_organization_with_owner(org_name text, org_slug text)
returns public.organizations
language plpgsql
security definer
set search_path = public
as $$
declare
  new_org public.organizations;
begin
  if auth.uid() is null then
    raise exception 'Authentication required';
  end if;

  insert into public.organizations (name, slug, created_by)
  values (trim(org_name), lower(trim(org_slug)), auth.uid())
  returning * into new_org;

  insert into public.organization_members (organization_id, user_id, role, invited_by)
  values (new_org.id, auth.uid(), 'super_admin', auth.uid());

  insert into public.audit_logs (organization_id, actor_user_id, action, resource_type, resource_id, details)
  values (new_org.id, auth.uid(), 'org.created', 'organization', new_org.id::text, jsonb_build_object('name', new_org.name, 'slug', new_org.slug));

  return new_org;
end;
$$;

-- -----------------------------------------------------------------------------
-- 8. Row Level Security (RLS) Policies — Enabled on EVERY Table
-- -----------------------------------------------------------------------------
alter table public.organizations enable row level security;
alter table public.users enable row level security;
alter table public.organization_members enable row level security;
alter table public.documents enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.tasks enable row level security;
alter table public.agent_runs enable row level security;
alter table public.approvals enable row level security;
alter table public.reports enable row level security;
alter table public.memories enable row level security;
alter table public.audit_logs enable row level security;

-- organizations
create policy "orgs_select_member" on public.organizations
  for select using (public.is_org_member(id));
create policy "orgs_update_admin" on public.organizations
  for update using (public.has_org_role(id, array['super_admin', 'admin']::public.org_role[]));
create policy "orgs_delete_super_admin" on public.organizations
  for delete using (public.has_org_role(id, array['super_admin']::public.org_role[]));

-- users (see self or fellow org members)
create policy "users_select_self_or_org_peer" on public.users
  for select using (
    id = auth.uid()
    or exists (
      select 1
      from public.organization_members m1
      join public.organization_members m2 on m1.organization_id = m2.organization_id
      where m1.user_id = auth.uid() and m2.user_id = public.users.id
    )
  );
create policy "users_update_self" on public.users
  for update using (id = auth.uid()) with check (id = auth.uid());

-- organization_members (NO direct self-promotion allowed!)
create policy "members_select_same_org" on public.organization_members
  for select using (public.is_org_member(organization_id));
create policy "members_insert_admin_only" on public.organization_members
  for insert with check (
    (public.has_org_role(organization_id, array['super_admin']::public.org_role[]))
    or (public.has_org_role(organization_id, array['admin']::public.org_role[]) and role = 'member')
  );
create policy "members_update_super_admin_only" on public.organization_members
  for update using (public.has_org_role(organization_id, array['super_admin']::public.org_role[]))
  with check (public.has_org_role(organization_id, array['super_admin']::public.org_role[]));
create policy "members_delete_admin_scoped" on public.organization_members
  for delete using (
    public.has_org_role(organization_id, array['super_admin']::public.org_role[])
    or (public.has_org_role(organization_id, array['admin']::public.org_role[]) and role = 'member')
  );

-- documents
create policy "documents_select_member" on public.documents
  for select using (public.is_org_member(organization_id));
create policy "documents_insert_admin" on public.documents
  for insert with check (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));
create policy "documents_update_admin" on public.documents
  for update using (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));
create policy "documents_delete_admin" on public.documents
  for delete using (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));

-- conversations
create policy "conversations_select_owner_or_admin" on public.conversations
  for select using (
    user_id = auth.uid()
    or public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[])
  );
create policy "conversations_insert_member" on public.conversations
  for insert with check (public.is_org_member(organization_id) and user_id = auth.uid());
create policy "conversations_delete_owner_or_admin" on public.conversations
  for delete using (
    user_id = auth.uid()
    or public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[])
  );

-- messages
create policy "messages_select_member" on public.messages
  for select using (public.is_org_member(organization_id));
create policy "messages_insert_member" on public.messages
  for insert with check (public.is_org_member(organization_id));

-- tasks
create policy "tasks_select_member" on public.tasks
  for select using (public.is_org_member(organization_id));
create policy "tasks_insert_member" on public.tasks
  for insert with check (public.is_org_member(organization_id));
create policy "tasks_update_member" on public.tasks
  for update using (public.is_org_member(organization_id));

-- agent_runs
create policy "agent_runs_select_member" on public.agent_runs
  for select using (public.is_org_member(organization_id));
create policy "agent_runs_insert_admin_or_service" on public.agent_runs
  for insert with check (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));

-- approvals
create policy "approvals_select_member" on public.approvals
  for select using (public.is_org_member(organization_id));
create policy "approvals_update_admin" on public.approvals
  for update using (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));

-- reports
create policy "reports_select_member" on public.reports
  for select using (public.is_org_member(organization_id));
create policy "reports_insert_member" on public.reports
  for insert with check (public.is_org_member(organization_id));
create policy "reports_delete_admin" on public.reports
  for delete using (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));

-- memories
create policy "memories_select_scoped" on public.memories
  for select using (
    (scope = 'organization' and public.is_org_member(organization_id))
    or (scope = 'user' and user_id = auth.uid() and public.is_org_member(organization_id))
  );
create policy "memories_write_scoped" on public.memories
  for all using (
    (scope = 'organization' and public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]))
    or (scope = 'user' and user_id = auth.uid() and public.is_org_member(organization_id))
  );

-- audit_logs (admin / super_admin read only; writes come from backend service role or triggers)
create policy "audit_logs_select_admin" on public.audit_logs
  for select using (public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[]));

-- -----------------------------------------------------------------------------
-- 9. Private Storage Bucket & Tenant-Scoped Storage Policies
-- Paths follow: {organization_id}/{document_id}_{filename}
-- -----------------------------------------------------------------------------
insert into storage.buckets (id, name, public)
values ('company-documents', 'company-documents', false)
on conflict (id) do nothing;

drop policy if exists "storage_read_org_docs" on storage.objects;
create policy "storage_read_org_docs" on storage.objects
  for select using (
    bucket_id = 'company-documents'
    and public.is_org_member(((storage.foldername(name))[1])::uuid)
  );

drop policy if exists "storage_write_org_docs_admin" on storage.objects;
create policy "storage_write_org_docs_admin" on storage.objects
  for insert with check (
    bucket_id = 'company-documents'
    and public.has_org_role(((storage.foldername(name))[1])::uuid, array['super_admin', 'admin']::public.org_role[])
  );

drop policy if exists "storage_update_org_docs_admin" on storage.objects;
create policy "storage_update_org_docs_admin" on storage.objects
  for update using (
    bucket_id = 'company-documents'
    and public.has_org_role(((storage.foldername(name))[1])::uuid, array['super_admin', 'admin']::public.org_role[])
  );

drop policy if exists "storage_delete_org_docs_admin" on storage.objects;
create policy "storage_delete_org_docs_admin" on storage.objects
  for delete using (
    bucket_id = 'company-documents'
    and public.has_org_role(((storage.foldername(name))[1])::uuid, array['super_admin', 'admin']::public.org_role[])
  );

