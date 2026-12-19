"""End-to-end tests for Research, Data Analyst, Report, and Supervisor agents."""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.agents.data_analyst import analyze_csv_text
from app.agents.research import NO_EVIDENCE_MESSAGE
from app.api.deps import get_email_service, get_llm_service, get_repository, get_vector_store
from app.core.config import Settings, get_settings
from app.main import create_app
from app.services.email_service import EmailService
from app.services.llm import GroqLLMService
from app.services.repository import InMemoryRepository
from app.services.vector_store import VectorStoreService

TEST_JWT_SECRET = "test-only-super-secret-signing-key-min-32-bytes"

SAMPLE_EXPENSES_CSV = """Employee,Department,Expense
Rahul,Engineering,4500
Priya,Marketing,7200
Amit,HR,3000
Sneha,Finance,12500
"""

SAMPLE_POLICY_TEXT = (
    "Expense Policy. Page 3. Local Travel Reimbursement: "
    "The maximum local travel reimbursement allowed is ₹5,000 per month per employee."
)


def make_token(user_id: str, email: str, full_name: str = "User") -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "aud": "authenticated",
            "exp": now + timedelta(hours=1),
            "iat": now,
            "user_metadata": {"full_name": full_name},
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def _setup_client():
    settings = Settings(
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        groq_api_key="",
        smtp_user="",
        smtp_password="",
    )
    repo = InMemoryRepository()
    store = VectorStoreService(settings)
    offline_llm = GroqLLMService(settings)
    offline_email = EmailService(settings)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_vector_store] = lambda: store
    app.dependency_overrides[get_llm_service] = lambda: offline_llm
    app.dependency_overrides[get_email_service] = lambda: offline_email

    return TestClient(app), repo, store


def test_data_analyst_deterministic_calculations_match_pdf_example():
    res = analyze_csv_text(
        SAMPLE_EXPENSES_CSV,
        dataset_name="November_Expenses.csv",
        policy_threshold=5000,
        currency="INR",
    )
    assert res["ok"] is True
    assert res["row_count"] == 4
    assert res["total"] == 27200.0
    assert res["average"] == 6800.0
    assert res["min"] == 3000.0
    assert res["max"] == 12500.0
    assert res["highest_group"] == "Finance"
    assert res["group_totals"] == {
        "Engineering": 4500.0,
        "Marketing": 7200.0,
        "HR": 3000.0,
        "Finance": 12500.0,
    }
    assert res["flagged_count"] == 2
    assert [r["label"] for r in res["flagged_records"]] == ["Sneha", "Priya"]


def test_end_to_end_multi_agent_workflow_with_auto_threshold_and_approval():
    client, _repo, _store = _setup_client()
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@nexora.com', 'Ananya')}"}
    member_h = {"Authorization": f"Bearer {make_token('u-member', 'rahul@nexora.com', 'Rahul')}"}

    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Nexora Technologies", "slug": "nexora"},
    ).json()["id"]
    client.get("/api/v1/auth/me", headers=member_h)
    client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner_h,
        json={"email": "rahul@nexora.com", "role": "member"},
    )

    # Admin uploads Expense Policy (.txt auto-extracted & indexed into pgvector/memory)
    policy_resp = client.post(
        f"/api/v1/organizations/{org_id}/documents/upload",
        headers=owner_h,
        data={"title": "Expense Policy", "department": "Finance", "category": "Policy"},
        files={"file": ("Expense_Policy.txt", SAMPLE_POLICY_TEXT.encode("utf-8"), "text/plain")},
    )
    assert policy_resp.status_code == 201
    assert policy_resp.json()["status"] == "indexed"
    assert policy_resp.json()["chunk_count"] == 1

    # Admin uploads November Expenses CSV (auto-ready for Data Analyst Agent)
    csv_resp = client.post(
        f"/api/v1/organizations/{org_id}/documents/upload",
        headers=owner_h,
        data={"title": "November Expenses", "department": "Finance", "category": "Dataset"},
        files={"file": ("November_Expenses.csv", SAMPLE_EXPENSES_CSV.encode("utf-8"), "text/csv")},
    )
    assert csv_resp.status_code == 201
    assert csv_resp.json()["status"] == "indexed"

    # Member submits full multi-agent task INCLUDING sensitive send_email action
    conv_id = client.post(
        f"/api/v1/organizations/{org_id}/conversations",
        headers=member_h,
        json={"title": "Expense Review"},
    ).json()["id"]

    msg_resp = client.post(
        f"/api/v1/organizations/{org_id}/conversations/{conv_id}/messages",
        headers=member_h,
        json={
            "content": (
                "Analyze November expenses against our travel policy, "
                "identify unusual spending, prepare a report, and send email to finance."
            )
        },
    )
    assert msg_resp.status_code == 201
    agent_msg = msg_resp.json()[1]
    assert set(agent_msg["metadata"]["selected_agents"]) == {
        "supervisor",
        "research",
        "data_analyst",
        "report",
    }
    assert agent_msg["metadata"]["report_id"] is not None
    assert agent_msg["metadata"]["approval_id"] is not None
    assert "₹27,200" in agent_msg["content"]
    assert "2 flagged" in agent_msg["content"]
    assert len(agent_msg["metadata"]["citations"]) == 1
    assert agent_msg["metadata"]["citations"][0]["document"] == "Expense_Policy.txt"

    # Verify persisted report contains structured sections + citations
    report = client.get(
        f"/api/v1/organizations/{org_id}/reports/{agent_msg['metadata']['report_id']}",
        headers=member_h,
    ).json()
    headings = [s["heading"] for s in report["sections"]]
    assert "1. Executive Summary" in headings
    assert "2. Total Company Expenses" in headings
    assert "3. Department-wise Expenses" in headings
    assert "4. Unusual Spending & Outliers" in headings
    assert "5. Policy Compliance" in headings
    assert "6. Recommendations" in headings

    # Verify agent_runs recorded for research, data_analyst, report
    runs = client.get(
        f"/api/v1/organizations/{org_id}/agent-runs",
        headers=member_h,
        params={"task_id": agent_msg["metadata"]["task_id"]},
    ).json()
    assert {r["agent_name"] for r in runs} == {"research", "data_analyst", "report"}

    # Verify sensitive send_email approval is pending & blocked for member (403)
    appr_id = agent_msg["metadata"]["approval_id"]
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/approvals/{appr_id}/decide",
            headers=member_h,
            json={"decision": "approved"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/approvals/{appr_id}/decide",
            headers=owner_h,
            json={"decision": "approved", "decision_note": "Verified by super_admin"},
        ).status_code
        == 200
    )

    # Confirm parent task status flipped from awaiting_approval -> completed
    updated_tasks = client.get(f"/api/v1/organizations/{org_id}/tasks", headers=owner_h).json()
    target_task = next(t for t in updated_tasks if t["id"] == agent_msg["metadata"]["task_id"])
    assert target_task["status"] == "completed"

    # Confirm policy & refusal queries do NOT trigger data_analyst just because a CSV exists
    refusal_task = client.post(
        f"/api/v1/organizations/{org_id}/tasks",
        headers=member_h,
        json={"user_query": "What is the CEO's private yacht allowance?"},
    ).json()
    assert "data_analyst" not in refusal_task["selected_agents"]
    assert NO_EVIDENCE_MESSAGE in refusal_task["final_response"]


def test_research_refusal_and_direct_csv_endpoint():
    client, _repo, _store = _setup_client()
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@empty.com', 'Owner')}"}

    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Empty Org", "slug": "empty-org"},
    ).json()["id"]

    # No documents indexed -> exact grounded refusal message
    task = client.post(
        f"/api/v1/organizations/{org_id}/tasks",
        headers=owner_h,
        json={"user_query": "What is our company maternity leave policy?"},
    )
    assert task.status_code == 201
    assert NO_EVIDENCE_MESSAGE in task.json()["final_response"]

    # Direct deterministic CSV endpoint works cleanly
    csv_res = client.post(
        f"/api/v1/organizations/{org_id}/analyze-csv",
        headers=owner_h,
        json={
            "csv_text": SAMPLE_EXPENSES_CSV,
            "dataset_name": "November_Expenses.csv",
            "policy_threshold": 5000,
        },
    )
    assert csv_res.status_code == 200
    assert csv_res.json()["total"] == 27200.0
    assert csv_res.json()["flagged_count"] == 2


def test_greetings_get_formal_helpful_response():
    client, _repo, _store = _setup_client()
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@greet.com', 'Owner')}"}
    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Greet Org", "slug": "greet-org"},
    ).json()["id"]

    for msg in ("hii", "Hello!", "good morning", "what can you do?"):
        task = client.post(
            f"/api/v1/organizations/{org_id}/tasks",
            headers=owner_h,
            json={"user_query": msg},
        ).json()
        assert task["selected_agents"] == ["supervisor"]
        assert "How can I help you today?" in task["final_response"]
        assert NO_EVIDENCE_MESSAGE not in task["final_response"]

    # Mixed greeting + real request must STILL run the multi-agent workflow
    mixed = client.post(
        f"/api/v1/organizations/{org_id}/tasks",
        headers=owner_h,
        json={"user_query": "Hi, analyze November expenses against our travel policy"},
    ).json()
    assert "research" in mixed["selected_agents"]
    assert "data_analyst" in mixed["selected_agents"]

