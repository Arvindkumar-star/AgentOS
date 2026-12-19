"""Supervisor Agent — stateful multi-agent orchestration matching LangGraph state design.

Executes:
1. Structured task planning & intent detection (including sensitive action check)
2. Parallel Research Agent + Data Analyst Agent execution when both are required
3. Report Generation Agent synthesis
4. Validation + Human-in-the-loop pause for sensitive external actions
"""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any

from app.agents.data_analyst import analyze_csv_text, extract_threshold_from_query
from app.agents.report import ReportAgent
from app.agents.research import ResearchAgent
from app.agents.state import AgentOSState
from app.services.llm import GroqLLMService
from app.services.vector_store import VectorStoreService

_SENSITIVE_ACTION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("send email", "send_email"),
    ("email the", "send_email"),
    ("send the report", "send_email"),
    ("send report", "send_email"),
    ("send to finance", "send_email"),
    ("company-wide email", "send_email"),
    ("modify employee", "modify_employee_record"),
    ("delete employee", "modify_employee_record"),
    ("issue refund", "issue_refund"),
    ("issue a refund", "issue_refund"),
)


_GREETING_RE = re.compile(
    r"^\s*(?:h+i+|h+e+l+o+|h+e+y+|good\s+(?:morning|afternoon|evening)|greetings|namaste|yo)[!.,\s]*$",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^\s*(?:thanks|thank\s+you|thank\s+you\s+so\s+much|thx|great\s+thanks|appreciate\s+it)[!.,\s]*$",
    re.IGNORECASE,
)
_HELP_RE = re.compile(
    r"^\s*(?:help|who\s+are\s+you|what\s+can\s+you\s+do|how\s+can\s+you\s+help)[?!.,\s]*$",
    re.IGNORECASE,
)


def detect_conversational_reply(query: str) -> str | None:
    """Return a formal direct response for pure greetings, thanks, or help queries."""
    if _GREETING_RE.match(query):
        return (
            "Hello! Welcome to AgentOS. I am your Supervisor Agent, coordinating specialized "
            "Research, Data Analyst, and Report agents for your organization.\n\n"
            "How can I help you today? You can ask me to search company policies, analyze "
            "expense datasets, or prepare structured business reports."
        )
    if _THANKS_RE.match(query):
        return (
            "You're welcome! Please let me know if there is anything else I can help you with today."
        )
    if _HELP_RE.match(query):
        return (
            "I am the AgentOS Supervisor Agent. Here is how I can assist you:\n"
            "• Policy Research — retrieve grounded answers with source citations from uploaded documents.\n"
            "• Data Analysis — run exact Python calculations and flag anomalies on CSV datasets.\n"
            "• Report Generation — compile structured business reports combining data and policy evidence.\n"
            "• Human Approval — pause before sensitive actions like sending emails.\n\n"
            "How can I help you today?"
        )
    return None


def detect_sensitive_action(query: str) -> str | None:
    q = query.lower()
    for phrase, action_type in _SENSITIVE_ACTION_KEYWORDS:
        if phrase in q:
            return action_type
    return None


def create_execution_plan(
    user_query: str,
    *,
    has_dataset: bool = False,
) -> tuple[list[dict[str, Any]], list[str], str | None]:
    q = user_query.lower()
    needs_research = any(
        k in q
        for k in ("policy", "handbook", "leave", "travel", "hr", "rule", "document", "guideline", "compliance", "limit", "security", "mfa", "password", "stipend", "remote", "allow")
    )
    # Only trigger Data Analyst when the query actually asks for data/financial analysis.
    # Having a CSV stored in the Knowledge Base must NOT hijack unrelated policy/refusal queries.
    needs_analysis = any(
        k in q
        for k in ("expense", "spend", "total", "sales", "csv", "excel", "budget", "analyz", "trend", "anomal", "unusual", "calculate", "average", "median", "dataset", "report")
    ) and not (
        "leave policy" in q and "expense" not in q and "spend" not in q
    )
    if "report" in q and not has_dataset and not any(
        k in q for k in ("expense", "spend", "total", "sales", "csv", "excel", "budget", "analyz", "trend", "anomal", "unusual", "calculate")
    ):
        needs_analysis = False
    needs_report = any(k in q for k in ("report", "summary", "summarize", "prepare", "export")) or (
        needs_research and needs_analysis
    )
    sensitive_action = detect_sensitive_action(user_query)

    if not needs_research and not needs_analysis:
        needs_research = True

    selected = ["supervisor"]
    plan: list[dict[str, Any]] = [
        {"step": 1, "agent": "supervisor", "action": "Understand request and create structured execution plan", "status": "completed"}
    ]
    step = 2
    if needs_research:
        selected.append("research")
        plan.append({"step": step, "agent": "research", "action": "Retrieve tenant-isolated policy evidence with citations", "status": "pending"})
        step += 1
    if needs_analysis:
        selected.append("data_analyst")
        plan.append({"step": step, "agent": "data_analyst", "action": "Run deterministic Python calculations and outlier detection", "status": "pending"})
        step += 1
    if needs_report:
        selected.append("report")
        plan.append({"step": step, "agent": "report", "action": "Compile structured report with supporting sources", "status": "pending"})
        step += 1
    if sensitive_action:
        plan.append(
            {
                "step": step,
                "agent": "supervisor",
                "action": f"Pause for human approval before executing '{sensitive_action}'",
                "status": "awaiting_approval",
            }
        )
    else:
        plan.append({"step": step, "agent": "supervisor", "action": "Validate findings and deliver final response", "status": "pending"})

    return plan, selected, sensitive_action


class SupervisorOrchestrator:
    def __init__(
        self,
        vector_store: VectorStoreService,
        llm: GroqLLMService | None = None,
    ) -> None:
        self.research_agent = ResearchAgent(vector_store, llm=llm)
        self.report_agent = ReportAgent(llm=llm)
        self.llm = llm

    async def execute(
        self,
        state: AgentOSState,
        *,
        csv_text: str | None = None,
        dataset_name: str = "dataset.csv",
        department: str | None = None,
        currency: str = "INR",
        policy_threshold: float | None = None,
    ) -> tuple[AgentOSState, list[dict[str, Any]], str | None]:
        """Run the full multi-agent workflow and return (final_state, agent_runs, sensitive_action)."""
        query = state.get("user_query", "")
        org_id = state.get("organization_id", "")

        direct_reply = detect_conversational_reply(query)
        if direct_reply is not None:
            plan = [
                {
                    "step": 1,
                    "agent": "supervisor",
                    "action": "Respond formally to greeting or general inquiry",
                    "status": "completed",
                }
            ]
            final_state: AgentOSState = {
                **state,
                "task_plan": plan,
                "selected_agents": ["supervisor"],
                "research_results": {},
                "analysis_results": {},
                "report_results": {},
                "approval_status": "not_required",
                "final_response": direct_reply,
                "errors": [],
            }
            return final_state, [], None

        plan, selected, sensitive_action = create_execution_plan(query, has_dataset=bool(csv_text))
        threshold = (
            policy_threshold if policy_threshold is not None else extract_threshold_from_query(query)
        )

        agent_runs: list[dict[str, Any]] = []
        research_res: dict[str, Any] | None = None
        analysis_res: dict[str, Any] | None = None
        report_res: dict[str, Any] | None = None

        # Run Research & Data Analyst concurrently when both are selected
        coros: dict[str, Any] = {}
        if "research" in selected:
            coros["research"] = self._run_research_timed(org_id, query, department)
        if "data_analyst" in selected:
            coros["data_analyst"] = self._run_analyst_timed(csv_text, dataset_name, threshold, currency)

        if coros:
            keys = list(coros.keys())
            outputs = await asyncio.gather(*(coros[k] for k in keys))
            for key, (res, duration_ms) in zip(keys, outputs):
                if key == "research":
                    research_res = res
                elif key == "data_analyst":
                    analysis_res = res
                agent_runs.append(
                    {
                        "agent_name": key,
                        "status": "completed",
                        "input_payload": {"query": query, "department": department},
                        "output_payload": res,
                        "duration_ms": duration_ms,
                    }
                )
                for step in plan:
                    if step["agent"] == key:
                        step["status"] = "completed"

        # If Research found a numeric policy limit and no explicit threshold was passed, re-check once!
        # Check both the synthesized answer and the raw grounded excerpts for exact numbers.
        if (
            analysis_res
            and analysis_res.get("ok")
            and threshold is None
            and research_res
            and research_res.get("grounded")
        ):
            excerpt_text = " ".join(e.get("content", "") for e in research_res.get("excerpts") or [])
            inferred = extract_threshold_from_query(research_res.get("answer", "")) or extract_threshold_from_query(excerpt_text)
            if inferred is not None:
                analysis_res = analyze_csv_text(
                    csv_text or "",
                    dataset_name=dataset_name,
                    policy_threshold=inferred,
                    currency=currency,
                )

        if "report" in selected:
            t0 = time.perf_counter()
            report_res = await self.report_agent.run(
                user_query=query,
                research_results=research_res,
                analysis_results=analysis_res,
                currency=currency,
            )
            dur = int((time.perf_counter() - t0) * 1000)
            agent_runs.append(
                {
                    "agent_name": "report",
                    "status": "completed",
                    "input_payload": {"has_research": bool(research_res), "has_analysis": bool(analysis_res)},
                    "output_payload": {"title": report_res["title"], "summary": report_res["summary"]},
                    "duration_ms": dur,
                }
            )
            for step in plan:
                if step["agent"] == "report":
                    step["status"] = "completed"

        # Final response composition — include policy answer when Research ran!
        if report_res:
            final_text = report_res["summary"]
            if research_res and research_res.get("grounded") and research_res.get("answer"):
                final_text += f"\n\nPolicy Finding: {research_res['answer']}"
        elif analysis_res and analysis_res.get("ok"):
            final_text = (
                f"Calculated total from {analysis_res['dataset']}: "
                f"{currency} {analysis_res['total']:,.2f} across {analysis_res['row_count']} rows "
                f"({analysis_res['flagged_count']} flagged)."
            )
        elif research_res:
            final_text = research_res["answer"]
        else:
            final_text = "Task completed."

        if sensitive_action:
            final_text += (
                f" Workflow paused: human approval is required before executing '{sensitive_action}'."
            )
            approval_status = "pending"
        else:
            approval_status = "not_required"
            plan[-1]["status"] = "completed"

        final_state: AgentOSState = {
            **state,
            "task_plan": plan,
            "selected_agents": selected,
            "research_results": research_res or {},
            "analysis_results": analysis_res or {},
            "report_results": report_res or {},
            "approval_status": approval_status,
            "final_response": final_text,
            "errors": [],
        }
        return final_state, agent_runs, sensitive_action

    async def _run_research_timed(
        self, org_id: str, query: str, department: str | None
    ) -> tuple[dict[str, Any], int]:
        t0 = time.perf_counter()
        res = await self.research_agent.run(
            organization_id=org_id,
            query=query,
            department=department,
        )
        return res, int((time.perf_counter() - t0) * 1000)

    async def _run_analyst_timed(
        self,
        csv_text: str | None,
        dataset_name: str,
        threshold: float | None,
        currency: str,
    ) -> tuple[dict[str, Any], int]:
        t0 = time.perf_counter()
        res = analyze_csv_text(
            csv_text or "",
            dataset_name=dataset_name,
            policy_threshold=threshold,
            currency=currency,
        )
        return res, int((time.perf_counter() - t0) * 1000)

