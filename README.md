<div align="center">

# AgentOS

### Autonomous Multi-Agent Enterprise Workforce Platform

Multi-tenant enterprise AI platform where specialized agents — **Supervisor**, **Research**, **Data Analyst**, and **Report** — collaborate over organization-isolated knowledge bases, deterministic analytics, human-in-the-loop approvals, and backend-enforced RBAC.

[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://agentos055.vercel.app)
[![Backend API](https://img.shields.io/badge/API_Health-Render-46E3B7?style=for-the-badge&logo=render&logoColor=000000)](https://agentos-backend-tf29.onrender.com/api/v1/health)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React_19-61DAFB?style=for-the-badge&logo=react&logoColor=000000)](https://react.dev)
[![Supabase](https://img.shields.io/badge/Supabase_+_pgvector-3FCF8E?style=for-the-badge&logo=supabase&logoColor=000000)](https://supabase.com)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_v4-38BDF8?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![Tests](https://img.shields.io/badge/Tests-20%2F20_Passing-22C55E?style=for-the-badge&logo=pytest&logoColor=white)](#testing--evaluation)
[![Eval](https://img.shields.io/badge/Eval_Harness-30%2F30-6366F1?style=for-the-badge)](#testing--evaluation)

</div>

---

## Live Links

| Service | URL | Notes |
|---|---|---|
| **Web App** | [agentos055.vercel.app](https://agentos055.vercel.app) | Includes one-click **Nexora Demo (Preview Mode)** + live Supabase Auth |
| **API Health** | [`/api/v1/health`](https://agentos-backend-tf29.onrender.com/api/v1/health) | Shows service readiness flags (never exposes secrets) |
| **API Docs** | [`/docs`](https://agentos-backend-tf29.onrender.com/docs) | Interactive Swagger UI |

---

## Overview

Instead of relying on a single general-purpose chatbot, **AgentOS** decomposes business requests across four specialized agents sharing a structured workflow state:

```mermaid
flowchart LR
    U["User (React UI)"] --> API["FastAPI Backend<br/>JWT Auth + RBAC + Tenancy"]
    API --> S["Supervisor Agent<br/>Plan &bull; Delegate &bull; Validate"]
    S -->|Parallel| R["Research Agent<br/>RAG + Citations"]
    S -->|Parallel| D["Data Analyst Agent<br/>Deterministic CSV Math"]
    R --> REP["Report Agent<br/>Structured Output"]
    D --> REP
    REP --> G{"Sensitive Action?"}
    G -->|Yes| H["Human Approval<br/>Dashboard Gate + SMTP"]
    G -->|No| OUT["Final Response<br/>+ PDF / MD / JSON Export"]
    H -->|Approved| OUT
    R -.-> PG[("Supabase PostgreSQL<br/>pgvector + FTS + RLS")]
    API -.-> ST[("Supabase Storage<br/>Private Bucket")]
    R -.-> LLM["Groq LLM<br/>openai/gpt-oss-120b"]
    REP -.-> LLM
```

---

## Key Features

- **4 Specialized AI Agents**
  - **Supervisor Agent** — handles formal greetings/help directly, creates structured execution plans, runs Research & Data Analyst concurrently (`asyncio.gather`), extracts numeric policy limits automatically, and pauses before sensitive actions (`send_email`, `modify_employee_record`, `issue_refund`).
  - **Research Agent** — tenant-isolated hybrid retrieval (`pgvector` cosine + keyword search) over uploaded `.pdf`, `.docx`, `.txt`, and `.md` files with source citations and strict grounded refusal when evidence is missing.
  - **Data Analyst Agent** — deterministic Python calculations (`total`, `average`, `median`, `min`, `max`, department breakdown, policy threshold breaches, statistical outliers) — never asks the LLM to do mental math. Includes an interactive **CSV Analyzer** sandbox in the Knowledge Base.
  - **Report Generation Agent** — compiles findings and citations into sequentially numbered structured reports exportable as **PDF**, **Markdown (`.md`)**, and **JSON (`.json`)**.
- **Enterprise Multi-Tenancy & RBAC (Foundational)**
  - Three roles (`super_admin`, `admin`, `member`) enforced independently by **FastAPI dependencies** and **Supabase Row Level Security (RLS)**.
  - Self-registration never grants elevated privileges; organization creation atomically assigns `super_admin`.
  - Self-lockout protection prevents admins from demoting or removing themselves.
  - Complete **audit log** trail for org creation, invites, role changes, document uploads/deletes, agent config updates, approvals, and email delivery status.
- **Real Email Delivery & Human-in-the-Loop Approvals**
  - Auto-extracts recipient email from chat prompts, provides an editable **Recipient Email** input on the Dashboard approval card, and sends formatted HTML + plain-text reports via Gmail SMTP upon admin approval.
  - Team member invitations trigger Supabase Auth invite accounts plus formatted welcome emails.
- **Responsive Dark UI & Preview Mode**
  - Built with React 19, Vite, and Tailwind CSS v4 (`Plus Jakarta Sans` + `Inter`).
  - Desktop sticky sidebar + mobile slide-over navigation drawer, split hero Auth screen with password visibility toggle, XSS-safe Markdown chat renderer, live processing indicators, and full **Nexora Technologies Preview Mode** for instant demos without logging in.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | React 19, Vite, Tailwind CSS v4, Lucide Icons | Responsive multi-screen SPA (Dashboard, Chat, Activity, Knowledge Base, Reports, Admin) |
| **Backend** | Python 3.13, FastAPI, Pydantic v2, `httpx` | REST API, JWT auth, RBAC enforcement, agent orchestration, CSV analytics |
| **Database & Vector Search** | Supabase (PostgreSQL + `pgvector` + FTS) | Single DB for relational records, Auth, HNSW vector search, and full-text keyword search |
| **File Storage** | Supabase Storage (Private Bucket) | Tenant-prefixed document storage (`{org_id}/{doc_id}_{filename}`) with RLS policies |
| **LLM Inference** | Groq (`openai/gpt-oss-120b`) | Grounded RAG synthesis and executive summary refinement (provider-swappable) |
| **Doc Parsing** | `pypdf`, `python-docx`, Python `csv` | Text extraction for PDF, DOCX, TXT, MD, and CSV datasets |
| **Embeddings** | Hugging Face `all-MiniLM-L6-v2` *(optional)* | 384-dim semantic vectors for `pgvector` (lazy-loaded; falls back cleanly to keyword search) |
| **Email** | Gmail SMTP (`smtplib` + TLS) | Approval-gated report emails and team member invite notifications |
| **Testing** | `pytest`, `pytest-asyncio` | Security, RBAC, tenancy, RAG, SMTP, and multi-agent workflow suite |
| **Hosting** | Vercel (Frontend) & Render (Backend) | Automated deployments from `main` |

---

## Role & Permission Matrix

| Feature | `super_admin` | `admin` | `member` |
|---|:---:|:---:|:---:|
| Create organization | Yes | No | No |
| Rename organization | Yes | No | No |
| Manage allowed org settings | Yes | Limited | No |
| Invite / remove members | Yes | Members only | No |
| Promote / demote admins | Yes | No | No |
| Upload / update / delete documents | Yes | Yes | No |
| Manage agent configuration | Yes | Yes | No |
| Decide human-in-the-loop approvals | Yes | Yes | No |
| View security & audit logs | Yes | Yes | No |
| Use AI workforce & CSV Analyzer | Yes | Yes | Yes |
| View & download permitted reports | Yes | Yes | Yes |

---

## Project Structure

```text
AgentOS/
├── supabase/
│   └── migrations/
│       ├── 0001_initial_schema.sql            # 12 core tables, triggers, RPC, RLS & Storage policies
│       └── 0002_pgvector_document_chunks.sql  # pgvector, document_chunks, HNSW + FTS hybrid search RPC
├── backend/
│   ├── app/
│   │   ├── agents/                            # Supervisor, Research, Data Analyst, Report, shared state
│   │   ├── api/v1/                            # auth, orgs, members, documents, workspace, audit, health
│   │   ├── core/                              # Settings, RBAC matrix, ES256/RS256/HS256 JWT verifier
│   │   ├── db/                                # Supabase admin & anon client factories
│   │   ├── evaluation/                        # 30-question eval dataset & metrics harness
│   │   ├── rag/                               # Text extraction, cleaning, chunking, grounded prompts
│   │   ├── schemas/                           # Pydantic v2 request/response models
│   │   ├── services/                          # Repository, Storage, pgvector, Groq, Embeddings, Email, Audit
│   │   └── main.py                            # FastAPI entrypoint, CORS, JSON error handler
│   ├── tests/                                 # 20 automated pytest cases (fully offline-isolated)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/                        # Layout drawer, CsvAnalyzerCard, OrgOnboarding, MarkdownMessage, Badge
    │   ├── context/                           # AppContext (live Supabase mode + Nexora Preview Mode)
    │   ├── data/                              # Preview Mode dataset & simulated multi-agent workflow
    │   ├── lib/                               # API client, Supabase client, PDF/MD/JSON report exporter
    │   └── pages/                             # Auth, Dashboard, Chat, Activity, Knowledge Base, Reports, Admin
    ├── package.json
    ├── vite.config.js
    └── .env.example
```

---

## Testing & Evaluation

Run both the full `pytest` suite and the 30-question evaluation harness offline (no API credits or real emails sent):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m app.evaluation.harness
```

| Evaluation Metric | Score |
|---|:---:|
| **Questions Passed** | **30 / 30** |
| **Retrieval Precision** | **85.00%** |
| **Retrieval Recall** | **100.00%** |
| **Answer Correctness** | **100.00%** |
| **Faithfulness (Grounded Refusal)** | **100.00%** |
| **Citation Accuracy** | **100.00%** |
| **Tool Success Rate** | **100.00%** |
| **Task Completion Rate** | **100.00%** |

---

## Local Setup

### 1. Clone & Configure Supabase

1. Run [`supabase/migrations/0001_initial_schema.sql`](supabase/migrations/0001_initial_schema.sql) in the **Supabase SQL Editor**.
2. Run [`supabase/migrations/0002_pgvector_document_chunks.sql`](supabase/migrations/0002_pgvector_document_chunks.sql) right after.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Fill in SUPABASE_*, GROQ_API_KEY, and optional SMTP_* values in backend/.env
uvicorn app.main:app --reload --port 8000
```

> **Optional semantic embeddings:** To enable local 384-dim vectors via Hugging Face, install `sentence-transformers` (downloads PyTorch):
> ```powershell
> pip install "sentence-transformers>=3.2.0"
> ```

### 3. Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
# Fill in VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY ONLY (never SERVICE_ROLE_KEY!)
npm run dev
```

Open `http://localhost:5173`.

---

## Environment Variables

<details>
<summary><strong>Backend (<code>backend/.env</code>)</strong></summary>

| Variable | Required | Description |
|---|:---:|---|
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend origins (no trailing slash) |
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Supabase public/publishable key |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase secret/service-role key (**backend only**) |
| `SUPABASE_JWT_SECRET` | Fallback | Legacy HS256 secret (modern `ES256`/`RS256` tokens verify via JWKS automatically) |
| `SUPABASE_STORAGE_BUCKET` | Yes | Private bucket name (default: `company-documents`) |
| `GROQ_API_KEY` | Yes | Groq API key for LLM inference |
| `LLM_PROVIDER` / `DEFAULT_MODEL` | Yes | Default: `groq` / `openai/gpt-oss-120b` |
| `SMTP_HOST` / `SMTP_PORT` | Optional | Default: `smtp.gmail.com` / `587` |
| `SMTP_USER` / `SMTP_PASSWORD` / `EMAIL_FROM` | Optional | Gmail address + 16-char Google App Password |
| `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Optional | Reserved for LangSmith tracing |

</details>

<details>
<summary><strong>Frontend (<code>frontend/.env</code>)</strong></summary>

| Variable | Required | Description |
|---|:---:|---|
| `VITE_API_BASE_URL` | Yes | Backend API base **including `/api/v1`** |
| `VITE_SUPABASE_URL` | Yes | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Yes | Supabase public/publishable key (**never put secret keys here**) |

</details>

---

## Deployment Notes

- **Frontend (Vercel):** Root directory `frontend`, Framework `Vite`, Build `npm run build`, Output `dist`. Save `VITE_*` variables with Type **`Config`**.
- **Backend (Render):** Root directory `backend`, Build `pip install -r requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Health check `/api/v1/health`. Set `CORS_ORIGINS` to your exact Vercel URL (no trailing slash).
- **Supabase Auth:** Under **Authentication → URL Configuration**, set **Site URL** to your Vercel domain and add `https://<your-app>.vercel.app/**` to **Redirect URLs**.
- **SMTP on Free Tiers:** Platforms like Render Free and Railway Free block outbound SMTP ports (`25`, `465`, `587`). Gmail SMTP works locally and on paid compute tiers; for free-tier production email delivery, switch to an HTTPS email API (e.g. Resend or Brevo).

---

<div align="center">

Built by **[Arvind Kumar](https://github.com/Arvindkumar-star)**

</div>
