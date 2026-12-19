"""Comprehensive security, RBAC, and multi-tenant isolation tests for AgentOS Phase 1."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_email_service, get_llm_service, get_repository, get_vector_store
from app.core.config import Settings, get_settings
from app.core.security import OrgRole
from app.main import create_app
from app.services.email_service import EmailService
from app.services.llm import GroqLLMService
from app.services.repository import InMemoryRepository

TEST_JWT_SECRET = "test-only-super-secret-signing-key-min-32-bytes"


def make_token(user_id: str, email: str, full_name: str = "Test User", expired: bool = False) -> str:
    now = datetime.now(timezone.utc)
    exp = now - timedelta(minutes=5) if expired else now + timedelta(hours=1)
    payload = {
        "sub": user_id,
        "email": email,
        "aud": "authenticated",
        "exp": exp,
        "iat": now,
        "user_metadata": {"full_name": full_name},
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env():
    repo = InMemoryRepository()
    vector_mock = MagicMock()
    vector_mock.delete_document_vectors.return_value = {"status": "deleted_mock"}

    test_settings = Settings(
        app_env="test",
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        llm_provider="groq",
        groq_api_key="",
        smtp_user="",
        smtp_password="",
    )

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_vector_store] = lambda: vector_mock
    app.dependency_overrides[get_llm_service] = lambda: GroqLLMService(test_settings)
    app.dependency_overrides[get_email_service] = lambda: EmailService(test_settings)

    client = TestClient(app)
    return {"client": client, "repo": repo, "vectors": vector_mock}


def test_health_endpoint_does_not_leak_secrets(env):
    resp = env["client"].get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["storage_backend"] == "memory"
    assert body["services"]["jwt_secret"] is True
    assert body["services"]["pgvector"] is False
    assert body["llm_provider"] == "groq"
    assert TEST_JWT_SECRET not in str(body)


def test_unauthenticated_and_invalid_tokens_rejected(env):
    client = env["client"]
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth_headers("not-a-jwt")).status_code == 401

    expired = make_token("u-exp", "exp@nexora.com", expired=True)
    assert client.get("/api/v1/auth/me", headers=auth_headers(expired)).status_code == 401


def test_self_registration_prevents_role_escalation(env):
    client = env["client"]
    token = make_token("u-new", "rahul@nexora.com", "Rahul")

    # Trying to self-select admin or super_admin must be rejected with 403
    for bad_role in ("admin", "super_admin", "ADMIN"):
        resp = client.post(
            "/api/v1/auth/register",
            headers=auth_headers(token),
            json={"email": "rahul@nexora.com", "full_name": "Rahul", "role": bad_role},
        )
        assert resp.status_code == 403

    # Registering without elevated role succeeds
    ok = client.post(
        "/api/v1/auth/register",
        headers=auth_headers(token),
        json={"email": "rahul@nexora.com", "full_name": "Rahul"},
    )
    assert ok.status_code == 200
    assert ok.json()["email"] == "rahul@nexora.com"


def test_full_rbac_matrix_and_admin_boundaries(env):
    client = env["client"]
    owner_token = make_token("u-owner", "owner@nexora.com", "Owner")
    admin_token = make_token("u-admin", "admin@nexora.com", "Admin")
    member_token = make_token("u-member", "member@nexora.com", "Member")

    # Owner creates org -> becomes super_admin
    org_resp = client.post(
        "/api/v1/organizations",
        headers=auth_headers(owner_token),
        json={"name": "Nexora Technologies", "slug": "nexora"},
    )
    assert org_resp.status_code == 201
    org_id = org_resp.json()["id"]

    # Duplicate slug rejected
    dup = client.post(
        "/api/v1/organizations",
        headers=auth_headers(owner_token),
        json={"name": "Nexora Copy", "slug": "nexora"},
    )
    assert dup.status_code == 409

    # Owner invites admin and member
    client.get("/api/v1/auth/me", headers=auth_headers(admin_token))
    client.get("/api/v1/auth/me", headers=auth_headers(member_token))

    inv_admin = client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=auth_headers(owner_token),
        json={"email": "admin@nexora.com", "role": "admin"},
    )
    assert inv_admin.status_code == 201

    inv_member = client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=auth_headers(admin_token),
        json={"email": "member@nexora.com", "role": "member"},
    )
    assert inv_member.status_code == 201

    # Admin CANNOT invite another admin or promote member to admin or remove an admin
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=auth_headers(admin_token),
            json={"email": "other@nexora.com", "role": "admin"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/members/u-member/role",
            headers=auth_headers(admin_token),
            json={"role": "admin"},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/organizations/{org_id}/members/u-owner",
            headers=auth_headers(admin_token),
        ).status_code
        == 403
    )

    # Admin cannot rename org, but CAN update allowed settings
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}",
            headers=auth_headers(admin_token),
            json={"name": "Renamed"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}",
            headers=auth_headers(admin_token),
            json={"settings": {"default_currency": "USD"}},
        ).status_code
        == 200
    )

    # Member CANNOT upload/update/delete docs, invite users, configure agents, or view audit logs
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/documents",
            headers=auth_headers(member_token),
            json={"title": "Sneaky Doc", "filename": "sneaky.pdf"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=auth_headers(member_token),
            json={"email": "friend@nexora.com", "role": "member"},
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/v1/organizations/{org_id}/agent-config",
            headers=auth_headers(member_token),
            json={"agent_config": {}},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/organizations/{org_id}/audit-logs",
            headers=auth_headers(member_token),
        ).status_code
        == 403
    )

    # Admin uploads a doc -> Member CAN read it -> Member CANNOT delete it -> Admin deletes it
    doc_resp = client.post(
        f"/api/v1/organizations/{org_id}/documents",
        headers=auth_headers(admin_token),
        json={"title": "Expense Policy", "filename": "Expense_Policy.pdf", "department": "Finance"},
    )
    assert doc_resp.status_code == 201
    doc_id = doc_resp.json()["id"]
    assert doc_resp.json()["storage_path"].startswith(f"{org_id}/{doc_id}_")

    assert (
        client.get(f"/api/v1/organizations/{org_id}/documents", headers=auth_headers(member_token)).status_code
        == 200
    )
    assert (
        client.delete(
            f"/api/v1/organizations/{org_id}/documents/{doc_id}",
            headers=auth_headers(member_token),
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/organizations/{org_id}/documents/{doc_id}",
            headers=auth_headers(admin_token),
        ).status_code
        == 204
    )
    env["vectors"].delete_document_vectors.assert_called_once_with(org_id, doc_id)

    # Audit logs capture all sensitive events
    audit_resp = client.get(
        f"/api/v1/organizations/{org_id}/audit-logs",
        headers=auth_headers(admin_token),
    )
    assert audit_resp.status_code == 200
    actions = {entry["action"] for entry in audit_resp.json()}
    assert {"org.created", "member.invited", "org.updated", "document.uploaded", "document.deleted"} <= actions


def test_strict_multi_tenant_isolation(env):
    client = env["client"]
    nexora_owner = make_token("u-nex", "owner@nexora.com", "Nexora Owner")
    technova_owner = make_token("u-tech", "owner@technova.com", "TechNova Owner")

    org_a = client.post(
        "/api/v1/organizations",
        headers=auth_headers(nexora_owner),
        json={"name": "Nexora Technologies", "slug": "nexora"},
    ).json()["id"]
    org_b = client.post(
        "/api/v1/organizations",
        headers=auth_headers(technova_owner),
        json={"name": "TechNova Solutions", "slug": "technova"},
    ).json()["id"]

    doc_b = client.post(
        f"/api/v1/organizations/{org_b}/documents",
        headers=auth_headers(technova_owner),
        json={"title": "TechNova Secret", "filename": "secret.pdf", "department": "HR"},
    ).json()["id"]

    # Nexora super_admin CANNOT access any TechNova resource
    assert client.get(f"/api/v1/organizations/{org_b}", headers=auth_headers(nexora_owner)).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_b}/members", headers=auth_headers(nexora_owner)).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_b}/documents", headers=auth_headers(nexora_owner)).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_b}/audit-logs", headers=auth_headers(nexora_owner)).status_code == 403
    assert (
        client.delete(
            f"/api/v1/organizations/{org_b}/documents/{doc_b}",
            headers=auth_headers(nexora_owner),
        ).status_code
        == 403
    )

    # Even querying Org B's document ID under Org A's URL returns 404
    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/documents/{doc_b}",
            headers=auth_headers(nexora_owner),
        ).status_code
        == 404
    )


def test_workspace_chat_plan_and_approval_rbac(env):
    client = env["client"]
    repo: InMemoryRepository = env["repo"]

    owner_token = make_token("u-owner", "owner@nexora.com", "Owner")
    member_token = make_token("u-member", "member@nexora.com", "Member")

    org_id = client.post(
        "/api/v1/organizations",
        headers=auth_headers(owner_token),
        json={"name": "Nexora", "slug": "nexora"},
    ).json()["id"]
    client.get("/api/v1/auth/me", headers=auth_headers(member_token))
    client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=auth_headers(owner_token),
        json={"email": "member@nexora.com", "role": "member"},
    )

    # Member CAN create a conversation and submit a query -> Supervisor generates stub task plan
    conv = client.post(
        f"/api/v1/organizations/{org_id}/conversations",
        headers=auth_headers(member_token),
        json={"title": "November Expenses"},
    ).json()
    msgs = client.post(
        f"/api/v1/organizations/{org_id}/conversations/{conv['id']}/messages",
        headers=auth_headers(member_token),
        json={"content": "Analyze November expenses against travel policy and prepare a report."},
    )
    assert msgs.status_code == 201
    assert len(msgs.json()) == 2
    assert set(msgs.json()[1]["metadata"]["selected_agents"]) == {
        "supervisor",
        "research",
        "data_analyst",
        "report",
    }

    # Seed a pending human approval request
    task_id = msgs.json()[1]["metadata"]["task_id"]
    approval = repo.create_approval(
        {
            "organization_id": org_id,
            "task_id": task_id,
            "requested_by_agent": "supervisor",
            "action_type": "send_email",
            "description": "Send November expense report to finance team.",
            "payload": {"to": "finance@nexora.com"},
            "status": "pending",
            "decided_by": None,
            "decision_note": None,
            "decided_at": None,
        }
    )

    # Member CANNOT approve sensitive action; super_admin CAN
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/approvals/{approval['id']}/decide",
            headers=auth_headers(member_token),
            json={"decision": "approved"},
        ).status_code
        == 403
    )
    approved = client.post(
        f"/api/v1/organizations/{org_id}/approvals/{approval['id']}/decide",
        headers=auth_headers(owner_token),
        json={"decision": "approved", "decision_note": "Looks accurate"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert OrgRole.SUPER_ADMIN.value == "super_admin"
