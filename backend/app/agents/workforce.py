"""Core 4-agent scaffolds ready for Phase 2/3 LangGraph orchestration.

Agents:
1. Supervisor Agent — request understanding, structured task planning, delegation, validation
2. Research Agent   — RAG over tenant-isolated company documents with source citations
3. Data Analyst     — deterministic Python/SQL calculations over structured CSV/Excel/SQL data
4. Report Agent     — structured business reports combining findings and citations
"""

from typing import Any

from app.agents.state import AgentOSState

AGENT_REGISTRY: list[dict[str, Any]] = [
    {
        "name": "supervisor",
        "title": "Supervisor Agent",
        "description": "Understands requests, builds structured task plans, delegates work, and validates outputs.",
        "phase": "Phase 3",
        "tools": ["plan_task", "delegate", "validate"],
    },
    {
        "name": "research",
        "title": "Research Agent",
        "description": "Retrieves grounded company policy evidence via hybrid RAG with page-level citations.",
        "phase": "Phase 2",
        "tools": ["document_search", "vector_retriever", "keyword_search", "reranker", "citation_generator"],
    },
    {
        "name": "data_analyst",
        "title": "Data Analyst Agent",
        "description": "Performs deterministic calculations, trend analysis, and anomaly detection on structured data.",
        "phase": "Phase 3",
        "tools": ["read_csv", "read_excel", "execute_sql", "calculate_statistics", "detect_anomalies", "generate_charts"],
    },
    {
        "name": "report",
        "title": "Report Generation Agent",
        "description": "Compiles research citations and analytical results into consistent, structured business reports.",
        "phase": "Phase 3",
        "tools": ["create_report", "format_citations"],
    },
]


def build_stub_task_plan(user_query: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Create a deterministic preview execution plan before LangGraph/LLM wiring in Phase 3."""
    query_lower = user_query.lower()
    selected: list[str] = ["supervisor"]
    plan: list[dict[str, Any]] = [
        {"step": 1, "agent": "supervisor", "action": "Parse user goal and build structured execution plan", "status": "completed"}
    ]

    needs_research = any(k in query_lower for k in ("policy", "handbook", "leave", "travel", "hr", "rule", "document", "guideline"))
    needs_analysis = any(k in query_lower for k in ("expense", "spend", "total", "sales", "csv", "excel", "budget", "analyz", "trend", "anomal"))
    needs_report = any(k in query_lower for k in ("report", "summary", "summarize", "prepare", "export"))

    if not needs_research and not needs_analysis:
        needs_research = True

    step = 2
    if needs_research:
        selected.append("research")
        plan.append({"step": step, "agent": "research", "action": "Retrieve relevant tenant-scoped company documents with citations", "status": "pending"})
        step += 1

    if needs_analysis:
        selected.append("data_analyst")
        plan.append({"step": step, "agent": "data_analyst", "action": "Run deterministic Python/SQL calculations and anomaly checks", "status": "pending"})
        step += 1

    if needs_report or (needs_research and needs_analysis):
        selected.append("report")
        plan.append({"step": step, "agent": "report", "action": "Generate structured report with supporting sources", "status": "pending"})
        step += 1

    plan.append({"step": step, "agent": "supervisor", "action": "Validate findings and deliver final response", "status": "pending"})
    return plan, selected


def run_placeholder_workflow(state: AgentOSState) -> AgentOSState:
    """Phase 1 placeholder returning a structured task plan without external LLM calls."""
    plan, selected = build_stub_task_plan(state.get("user_query", ""))
    return {
        **state,
        "task_plan": plan,
        "selected_agents": selected,
        "approval_status": "not_required",
        "final_response": (
            "Task plan prepared by Supervisor Agent (Phase 1 preview mode). "
            "Connect Supabase pgvector and Groq to execute live RAG and multi-agent tools."
        ),
        "errors": [],
    }

