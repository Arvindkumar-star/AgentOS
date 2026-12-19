"""Workspace schemas: conversations, messages, tasks, agent runs, approvals, reports, memories."""

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field

AgentName = Literal["supervisor", "research", "data_analyst", "report"]
TaskStatus = Literal["pending", "planning", "running", "awaiting_approval", "completed", "failed", "cancelled"]
ApprovalStatus = Literal["pending", "approved", "rejected"]
SenderType = Literal["user", "agent", "system"]


class ConversationCreate(BaseModel):
    title: str = Field(default="New Workforce Session", min_length=1, max_length=160)


class ConversationResponse(BaseModel):
    id: str
    organization_id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class MessageResponse(BaseModel):
    id: str
    organization_id: str
    conversation_id: str
    sender_type: SenderType
    agent_name: AgentName | None = None
    content: str
    metadata: dict[str, Any]
    created_at: datetime


class TaskCreate(BaseModel):
    user_query: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class TaskResponse(BaseModel):
    id: str
    organization_id: str
    conversation_id: str | None = None
    created_by: str | None = None
    user_query: str
    status: TaskStatus
    task_plan: list[dict[str, Any]]
    selected_agents: list[str]
    final_response: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class AgentRunResponse(BaseModel):
    id: str
    organization_id: str
    task_id: str
    agent_name: AgentName
    status: TaskStatus
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    duration_ms: int | None = None
    token_usage: dict[str, Any]
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    decision_note: str = Field(default="", max_length=1000)
    recipient_email: str | None = Field(default=None, max_length=254)


class ApprovalResponse(BaseModel):
    id: str
    organization_id: str
    task_id: str
    requested_by_agent: AgentName
    action_type: str
    description: str
    payload: dict[str, Any]
    status: ApprovalStatus
    decided_by: str | None = None
    decision_note: str | None = None
    decided_at: datetime | None = None
    created_at: datetime


class ReportResponse(BaseModel):
    id: str
    organization_id: str
    task_id: str | None = None
    created_by: str | None = None
    title: str
    summary: str
    sections: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    format: str
    created_at: datetime
    updated_at: datetime


class MemoryCreate(BaseModel):
    scope: Literal["organization", "user"] = "user"
    memory_key: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=2000)
    metadata: dict[str, Any] = {}


class MemoryResponse(BaseModel):
    id: str
    organization_id: str
    user_id: str | None = None
    scope: Literal["organization", "user"]
    memory_key: str
    content: str
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseModel):
    id: str
    organization_id: str
    actor_user_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    details: dict[str, Any]
    created_at: datetime

