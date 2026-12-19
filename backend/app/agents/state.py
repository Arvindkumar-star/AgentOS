"""Shared LangGraph workflow state matching AgentOS specification (page 24)."""

from typing import Any, TypedDict


class AgentOSState(TypedDict, total=False):
    user_query: str
    organization_id: str
    user_id: str
    task_id: str
    task_plan: list[dict[str, Any]]
    selected_agents: list[str]
    research_results: dict[str, Any]
    analysis_results: dict[str, Any]
    report_results: dict[str, Any]
    approval_status: str
    final_response: str
    errors: list[str]

