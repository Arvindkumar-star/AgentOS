"""Workspace endpoints: agents, conversations, messages, tasks, CSV analytics, approvals, reports, memories."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, Field

from app.agents.data_analyst import analyze_csv_text
from app.agents.supervisor import SupervisorOrchestrator
from app.agents.workforce import AGENT_REGISTRY
from app.api.deps import (
    OrgContext,
    get_email_service,
    get_llm_service,
    get_repository,
    get_vector_store,
    require_permission,
)
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import OrgRole, Permission
from app.schemas.workspace import (
    AgentRunResponse,
    ApprovalDecisionRequest,
    ApprovalResponse,
    ConversationCreate,
    ConversationResponse,
    MemoryCreate,
    MemoryResponse,
    MessageCreate,
    MessageResponse,
    ReportResponse,
    TaskCreate,
    TaskResponse,
)
from app.services.audit import record_audit
from app.services.email_service import EmailService, extract_email_from_text, format_report_email, is_valid_email
from app.services.llm import GroqLLMService
from app.services.repository import Repository
from app.services.vector_store import VectorStoreService

router = APIRouter(prefix="/organizations/{org_id}", tags=["workspace"])


class AnalyzeCSVRequest(BaseModel):
    csv_text: str = Field(min_length=1)
    dataset_name: str = Field(default="dataset.csv", max_length=120)
    policy_threshold: float | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", max_length=10)


def _find_latest_csv_document(repo: Repository, org_id: str) -> tuple[str | None, str]:
    """Return (csv_text, filename) for the most recent CSV dataset in this org."""
    for doc in repo.list_documents(org_id):
        meta = doc.get("metadata") or {}
        if doc["filename"].lower().endswith(".csv") and meta.get("csv_text"):
            return str(meta["csv_text"]), doc["filename"]
    return None, "dataset.csv"


def _persist_workflow_artifacts(
    repo: Repository,
    ctx: OrgContext,
    *,
    task_id: str,
    final_state: dict[str, Any],
    agent_runs: list[dict[str, Any]],
    sensitive_action: str | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    now_iso = datetime.now(timezone.utc).isoformat()
    for run in agent_runs:
        repo.create_agent_run(
            {
                "organization_id": ctx.organization_id,
                "task_id": task_id,
                "agent_name": run["agent_name"],
                "status": run["status"],
                "input_payload": run["input_payload"],
                "output_payload": run["output_payload"],
                "duration_ms": run["duration_ms"],
                "token_usage": {},
                "error_message": None,
                "started_at": now_iso,
                "completed_at": now_iso,
            }
        )

    created_report = None
    report_data = final_state.get("report_results") or {}
    if report_data.get("title"):
        created_report = repo.create_report(
            {
                "organization_id": ctx.organization_id,
                "task_id": task_id,
                "created_by": ctx.user.id,
                "title": report_data["title"],
                "summary": report_data["summary"],
                "sections": report_data["sections"],
                "citations": report_data["citations"],
                "format": report_data.get("format", "structured_json"),
            }
        )

    created_approval = None
    if sensitive_action:
        recipient_email = (
            extract_email_from_text(final_state.get("user_query", ""))
            if sensitive_action == "send_email"
            else None
        )
        created_approval = repo.create_approval(
            {
                "organization_id": ctx.organization_id,
                "task_id": task_id,
                "requested_by_agent": "supervisor",
                "action_type": sensitive_action,
                "description": f"Approve sensitive action '{sensitive_action}' requested by: {final_state.get('user_query', '')[:160]}",
                "payload": {
                    "report_id": created_report["id"] if created_report else None,
                    "recipient_email": recipient_email,
                },
                "status": "pending",
                "decided_by": None,
                "decision_note": None,
                "decided_at": None,
            }
        )
    return created_report, created_approval


# --- Agent Registry ---
@router.get("/agents")
def list_agents(
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[dict]:
    org = repo.get_organization(ctx.organization_id) or {}
    config = org.get("agent_config") or {}
    return [
        {
            **agent,
            "enabled": config.get(agent["name"], {}).get("enabled", True),
            "configured_tools": config.get(agent["name"], {}).get("tools", agent["tools"]),
        }
        for agent in AGENT_REGISTRY
    ]


# --- Direct Data Analyst Deterministic Tool ---
@router.post("/analyze-csv")
def analyze_csv(
    payload: AnalyzeCSVRequest,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
) -> dict[str, Any]:
    return analyze_csv_text(
        payload.csv_text,
        dataset_name=payload.dataset_name,
        policy_threshold=payload.policy_threshold,
        currency=payload.currency,
    )


# --- Conversations & Messages ---
@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[ConversationResponse]:
    include_all = ctx.role in (OrgRole.SUPER_ADMIN, OrgRole.ADMIN)
    convs = repo.list_conversations(ctx.organization_id, ctx.user.id, include_all=include_all)
    return [ConversationResponse(**c) for c in convs]


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> ConversationResponse:
    conv = repo.create_conversation(ctx.organization_id, ctx.user.id, payload.title)
    return ConversationResponse(**conv)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages(
    conversation_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[MessageResponse]:
    if not repo.get_conversation(ctx.organization_id, conversation_id):
        raise NotFoundError("Conversation not found in this organization.")
    return [MessageResponse(**m) for m in repo.list_messages(ctx.organization_id, conversation_id)]


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    conversation_id: str,
    payload: MessageCreate,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
    vectors: VectorStoreService = Depends(get_vector_store),
    llm: GroqLLMService = Depends(get_llm_service),
) -> list[MessageResponse]:
    if not repo.get_conversation(ctx.organization_id, conversation_id):
        raise NotFoundError("Conversation not found in this organization.")

    user_msg = repo.create_message(
        {
            "organization_id": ctx.organization_id,
            "conversation_id": conversation_id,
            "sender_type": "user",
            "agent_name": None,
            "content": payload.content,
            "metadata": {"user_id": ctx.user.id},
        }
    )

    org = repo.get_organization(ctx.organization_id) or {}
    currency = (org.get("settings") or {}).get("default_currency", "INR")
    csv_text, dataset_name = _find_latest_csv_document(repo, ctx.organization_id)

    orchestrator = SupervisorOrchestrator(vectors, llm=llm)
    final_state, agent_runs, sensitive_action = await orchestrator.execute(
        {
            "user_query": payload.content,
            "organization_id": ctx.organization_id,
            "user_id": ctx.user.id,
        },
        csv_text=csv_text,
        dataset_name=dataset_name,
        currency=currency,
    )

    task_status = "awaiting_approval" if sensitive_action else "completed"
    task = repo.create_task(
        {
            "organization_id": ctx.organization_id,
            "conversation_id": conversation_id,
            "created_by": ctx.user.id,
            "user_query": payload.content,
            "status": task_status,
            "task_plan": final_state["task_plan"],
            "selected_agents": final_state["selected_agents"],
            "final_response": final_state["final_response"],
            "error_message": None,
        }
    )

    created_report, created_approval = _persist_workflow_artifacts(
        repo,
        ctx,
        task_id=task["id"],
        final_state=final_state,
        agent_runs=agent_runs,
        sensitive_action=sensitive_action,
    )

    agent_msg = repo.create_message(
        {
            "organization_id": ctx.organization_id,
            "conversation_id": conversation_id,
            "sender_type": "agent",
            "agent_name": "supervisor",
            "content": final_state["final_response"],
            "metadata": {
                "task_id": task["id"],
                "task_plan": final_state["task_plan"],
                "selected_agents": final_state["selected_agents"],
                "report_id": created_report["id"] if created_report else None,
                "approval_id": created_approval["id"] if created_approval else None,
                "citations": (final_state.get("research_results") or {}).get("citations", []),
            },
        }
    )

    return [MessageResponse(**user_msg), MessageResponse(**agent_msg)]


# --- Tasks & Agent Runs ---
@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[TaskResponse]:
    return [TaskResponse(**t) for t in repo.list_tasks(ctx.organization_id)]


@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
    vectors: VectorStoreService = Depends(get_vector_store),
    llm: GroqLLMService = Depends(get_llm_service),
) -> TaskResponse:
    org = repo.get_organization(ctx.organization_id) or {}
    currency = (org.get("settings") or {}).get("default_currency", "INR")
    csv_text, dataset_name = _find_latest_csv_document(repo, ctx.organization_id)

    orchestrator = SupervisorOrchestrator(vectors, llm=llm)
    final_state, agent_runs, sensitive_action = await orchestrator.execute(
        {
            "user_query": payload.user_query,
            "organization_id": ctx.organization_id,
            "user_id": ctx.user.id,
        },
        csv_text=csv_text,
        dataset_name=dataset_name,
        currency=currency,
    )

    task_status = "awaiting_approval" if sensitive_action else "completed"
    task = repo.create_task(
        {
            "organization_id": ctx.organization_id,
            "conversation_id": payload.conversation_id,
            "created_by": ctx.user.id,
            "user_query": payload.user_query,
            "status": task_status,
            "task_plan": final_state["task_plan"],
            "selected_agents": final_state["selected_agents"],
            "final_response": final_state["final_response"],
            "error_message": None,
        }
    )
    _persist_workflow_artifacts(
        repo,
        ctx,
        task_id=task["id"],
        final_state=final_state,
        agent_runs=agent_runs,
        sensitive_action=sensitive_action,
    )
    return TaskResponse(**task)


@router.get("/agent-runs", response_model=list[AgentRunResponse])
def list_agent_runs(
    task_id: str | None = Query(default=None),
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[AgentRunResponse]:
    return [AgentRunResponse(**r) for r in repo.list_agent_runs(ctx.organization_id, task_id=task_id)]


# --- Human-in-the-loop Approvals ---
@router.get("/approvals", response_model=list[ApprovalResponse])
def list_approvals(
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[ApprovalResponse]:
    return [ApprovalResponse(**a) for a in repo.list_approvals(ctx.organization_id, status=status_filter)]


@router.post("/approvals/{approval_id}/decide", response_model=ApprovalResponse)
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    ctx: OrgContext = Depends(require_permission(Permission.APPROVALS_DECIDE)),
    repo: Repository = Depends(get_repository),
    email_service: EmailService = Depends(get_email_service),
) -> ApprovalResponse:
    existing = repo.get_approval(ctx.organization_id, approval_id)
    if not existing:
        raise NotFoundError("Approval request not found in this organization.")
    if existing["status"] != "pending":
        raise ConflictError("Approval request has already been decided.")

    approval_payload = dict(existing.get("payload") or {})
    delivery_result: dict[str, Any] | None = None

    if payload.decision == "approved" and existing["action_type"] == "send_email":
        recipient = (payload.recipient_email or approval_payload.get("recipient_email") or "").strip()
        if email_service.configured:
            if not recipient or not is_valid_email(recipient):
                raise BadRequestError("Please enter a valid recipient email address before approving.")
        if recipient:
            approval_payload["recipient_email"] = recipient

        org = repo.get_organization(ctx.organization_id) or {}
        org_name = org.get("name", "AgentOS")
        report_id = approval_payload.get("report_id")
        report = repo.get_report(ctx.organization_id, report_id) if report_id else None
        subject, text_body, html_body = format_report_email(
            org_name=org_name,
            report=report,
            fallback_description=existing["description"],
        )
        delivery_result = email_service.send_email(
            to_email=recipient,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        approval_payload["email_delivery"] = delivery_result

    updated = repo.update_approval(
        ctx.organization_id,
        approval_id,
        {
            "status": payload.decision,
            "payload": approval_payload,
            "decided_by": ctx.user.id,
            "decision_note": payload.decision_note,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    # Sync parent task status & paused plan step so Agent Activity/Dashboard update immediately.
    parent_task = repo.get_task(ctx.organization_id, existing["task_id"])
    if parent_task:
        new_task_status = "completed" if payload.decision == "approved" else "cancelled"
        updated_plan = []
        for step in parent_task.get("task_plan") or []:
            if step.get("status") == "awaiting_approval":
                updated_plan.append({**step, "status": new_task_status})
            else:
                updated_plan.append(step)
        repo.update_task(
            ctx.organization_id,
            parent_task["id"],
            {"status": new_task_status, "task_plan": updated_plan},
        )

    audit_details: dict[str, Any] = {
        "action_type": existing["action_type"],
        "note": payload.decision_note,
    }
    if delivery_result:
        audit_details["email_delivery"] = delivery_result

    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action=f"approval.{payload.decision}",
        resource_type="approval",
        resource_id=approval_id,
        details=audit_details,
    )
    return ApprovalResponse(**updated)


# --- Reports ---
@router.get("/reports", response_model=list[ReportResponse])
def list_reports(
    ctx: OrgContext = Depends(require_permission(Permission.REPORTS_READ)),
    repo: Repository = Depends(get_repository),
) -> list[ReportResponse]:
    return [ReportResponse(**r) for r in repo.list_reports(ctx.organization_id)]


@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.REPORTS_READ)),
    repo: Repository = Depends(get_repository),
) -> ReportResponse:
    report = repo.get_report(ctx.organization_id, report_id)
    if not report:
        raise NotFoundError("Report not found in this organization.")
    return ReportResponse(**report)


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    ctx: OrgContext = Depends(require_permission(Permission.REPORTS_DELETE)),
    repo: Repository = Depends(get_repository),
) -> Response:
    if not repo.delete_report(ctx.organization_id, report_id):
        raise NotFoundError("Report not found in this organization.")
    record_audit(
        repo,
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action="report.deleted",
        resource_type="report",
        resource_id=report_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Memories ---
@router.get("/memories", response_model=list[MemoryResponse])
def list_memories(
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> list[MemoryResponse]:
    return [MemoryResponse(**m) for m in repo.list_memories(ctx.organization_id, ctx.user.id)]


@router.post("/memories", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
def create_memory(
    payload: MemoryCreate,
    ctx: OrgContext = Depends(require_permission(Permission.AGENTS_USE)),
    repo: Repository = Depends(get_repository),
) -> MemoryResponse:
    if payload.scope == "organization" and ctx.role not in (OrgRole.SUPER_ADMIN, OrgRole.ADMIN):
        raise ForbiddenError("Only admins can create organization-wide memories.")

    memory = repo.create_memory(
        {
            "organization_id": ctx.organization_id,
            "user_id": None if payload.scope == "organization" else ctx.user.id,
            "scope": payload.scope,
            "memory_key": payload.memory_key,
            "content": payload.content,
            "metadata": payload.metadata,
        }
    )
    return MemoryResponse(**memory)
