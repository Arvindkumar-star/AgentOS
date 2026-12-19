-- =============================================================================
-- AgentOS — Migration 0002: pgvector Document Chunks & Hybrid Search RPC
-- Run this in the Supabase Dashboard -> SQL Editor AFTER 0001_initial_schema.sql
-- Uses 384 dimensions to match Hugging Face all-MiniLM-L6-v2 embeddings.
-- =============================================================================

-- Enable pgvector extension
create extension if not exists vector;

-- -----------------------------------------------------------------------------
-- 1. Document Chunks Table (vectors + full-text search + metadata)
-- -----------------------------------------------------------------------------
create table if not exists public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete cascade,
  chunk_index integer not null check (chunk_index >= 0),
  content text not null,
  page_number integer,
  department text not null default 'General',
  category text not null default 'Policy',
  metadata jsonb not null default '{}'::jsonb,
  embedding vector(384),
  fts tsvector generated always as (to_tsvector('english', coalesce(content, ''))) stored,
  created_at timestamptz not null default timezone('utc', now()),
  unique (document_id, chunk_index)
);

-- Indexes for fast tenant-filtered semantic + keyword retrieval
create index if not exists idx_document_chunks_org_doc
  on public.document_chunks (organization_id, document_id);

create index if not exists idx_document_chunks_org_dept
  on public.document_chunks (organization_id, department);

create index if not exists idx_document_chunks_fts
  on public.document_chunks using gin (fts);

create index if not exists idx_document_chunks_embedding_hnsw
  on public.document_chunks using hnsw (embedding vector_cosine_ops);

-- -----------------------------------------------------------------------------
-- 2. Strict Row Level Security (tenant isolation + RBAC)
-- -----------------------------------------------------------------------------
alter table public.document_chunks enable row level security;

drop policy if exists "document_chunks_select_member" on public.document_chunks;
create policy "document_chunks_select_member" on public.document_chunks
  for select using (public.is_org_member(organization_id));

drop policy if exists "document_chunks_insert_admin" on public.document_chunks;
create policy "document_chunks_insert_admin" on public.document_chunks
  for insert with check (
    public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[])
  );

drop policy if exists "document_chunks_update_admin" on public.document_chunks;
create policy "document_chunks_update_admin" on public.document_chunks
  for update using (
    public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[])
  );

drop policy if exists "document_chunks_delete_admin" on public.document_chunks;
create policy "document_chunks_delete_admin" on public.document_chunks
  for delete using (
    public.has_org_role(organization_id, array['super_admin', 'admin']::public.org_role[])
  );

-- -----------------------------------------------------------------------------
-- 3. Tenant-Isolated Hybrid Search RPC (Semantic + Keyword via RRF)
-- -----------------------------------------------------------------------------
create or replace function public.match_document_chunks(
  target_org_id uuid,
  query_text text,
  query_embedding vector(384),
  match_count integer default 8,
  target_department text default null,
  semantic_weight float default 0.65,
  keyword_weight float default 0.35
)
returns table (
  id uuid,
  document_id uuid,
  chunk_index integer,
  content text,
  page_number integer,
  department text,
  category text,
  metadata jsonb,
  semantic_score float,
  keyword_score float,
  combined_score float
)
language sql
stable
as $$
  with semantic as (
    select
      c.id,
      c.document_id,
      c.chunk_index,
      c.content,
      c.page_number,
      c.department,
      c.category,
      c.metadata,
      (1 - (c.embedding <=> query_embedding))::float as sim_score
    from public.document_chunks c
    where c.organization_id = target_org_id
      and (target_department is null or lower(c.department) = lower(target_department))
      and c.embedding is not null
    order by c.embedding <=> query_embedding
    limit greatest(match_count * 3, 20)
  ),
  keyword as (
    select
      c.id,
      c.document_id,
      c.chunk_index,
      c.content,
      c.page_number,
      c.department,
      c.category,
      c.metadata,
      ts_rank_cd(c.fts, websearch_to_tsquery('english', query_text))::float as kw_score
    from public.document_chunks c
    where c.organization_id = target_org_id
      and (target_department is null or lower(c.department) = lower(target_department))
      and query_text is not null
      and length(trim(query_text)) > 0
      and c.fts @@ websearch_to_tsquery('english', query_text)
    order by kw_score desc
    limit greatest(match_count * 3, 20)
  ),
  combined as (
    select
      coalesce(s.id, k.id) as id,
      coalesce(s.document_id, k.document_id) as document_id,
      coalesce(s.chunk_index, k.chunk_index) as chunk_index,
      coalesce(s.content, k.content) as content,
      coalesce(s.page_number, k.page_number) as page_number,
      coalesce(s.department, k.department) as department,
      coalesce(s.category, k.category) as category,
      coalesce(s.metadata, k.metadata) as metadata,
      coalesce(s.sim_score, 0.0)::float as semantic_score,
      coalesce(k.kw_score, 0.0)::float as keyword_score,
      (semantic_weight * coalesce(s.sim_score, 0.0) + keyword_weight * least(coalesce(k.kw_score, 0.0), 1.0))::float as combined_score
    from semantic s
    full outer join keyword k on s.id = k.id
  )
  select *
  from combined
  order by combined_score desc
  limit match_count;
$$;

