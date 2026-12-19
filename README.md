# AgentOS

**Autonomous Multi-Agent Enterprise Workforce Platform**

Multi-tenant enterprise platform where specialized AI agents (**Supervisor**, **Research**, **Data Analyst**, **Report**) collaborate through LangGraph over organization-isolated knowledge bases (**Supabase PostgreSQL + pgvector + Storage**) and **Groq** LLM inference.

## Chosen Stack Decisions

- **Single database platform:** **Supabase PostgreSQL + `pgvector`** (no separate Qdrant account required) — stores relational data, Auth, private file Storage, document chunks, full-text keyword search, and vector embeddings with native Row Level Security.
- **LLM inference:** **Groq** (`openai/gpt-oss-120b` default, swappable via `.env`).
- **Docker & deployment:** Deferred for now.

## Project Structure

```text
AgentOS/
├── supabase/
│   └── migrations/
│       ├── 0001_initial_schema.sql            # Multi-tenant Postgres schema + RLS + Storage policies
│       └── 0002_pgvector_document_chunks.sql  # pgvector extension, document_chunks, HNSW + FTS hybrid search RPC
├── backend/                                   # Python + FastAPI backend
│   ├── app/
│   │   ├── api/v1/                            # REST endpoints (auth, orgs, members, docs, workspace, audit)
│   │   ├── core/                              # Config, RBAC permissions, JWT verification, exceptions
│   │   ├── db/                                # Supabase client wiring
│   │   ├── schemas/                           # Pydantic v2 models
│   │   ├── services/                          # Repository, Storage, pgvector store, Groq LLM factory, Audit logger
│   │   ├── agents/                            # LangGraph shared state & 4 core agent scaffolds
│   │   └── rag/                               # Stage 1 text cleaning/chunking/metadata + Stage 2 grounded citations
│   └── tests/                                 # Pytest suite (RBAC, tenancy, RAG chunking, pgvector isolation)
└── frontend/                                  # React + Vite + Tailwind CSS UI
```

## Running Locally (No Docker)

### 1. Backend

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

### 2. Run Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Frontend

```powershell
cd frontend
npm run dev
```

App: `http://localhost:5173`

## Connecting Supabase & Groq When Ready

1. Open the **SQL Editor** in your Supabase dashboard.
2. Run [`supabase/migrations/0001_initial_schema.sql`](supabase/migrations/0001_initial_schema.sql).
3. Run [`supabase/migrations/0002_pgvector_document_chunks.sql`](supabase/migrations/0002_pgvector_document_chunks.sql).
4. Fill in `backend/.env`:
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
   - `GROQ_API_KEY` (with `LLM_PROVIDER=groq`, `DEFAULT_MODEL=openai/gpt-oss-120b`)
5. Fill in `frontend/.env`:
   - `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (public keys only — never `SERVICE_ROLE_KEY`)
