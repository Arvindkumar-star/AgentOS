"""Tests for Gmail SMTP EmailService and approval-triggered email delivery."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import jwt
from fastapi.testclient import TestClient

from app.api.deps import get_email_service, get_llm_service, get_repository, get_vector_store
from app.core.config import Settings, get_settings
from app.main import create_app
from app.services.email_service import EmailService, extract_email_from_text
from app.services.llm import GroqLLMService
from app.services.repository import InMemoryRepository
from app.services.vector_store import VectorStoreService

TEST_JWT_SECRET = "test-only-super-secret-signing-key-min-32-bytes"


def make_token(user_id: str, email: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "email": email,
            "aud": "authenticated",
            "exp": now + timedelta(hours=1),
            "iat": now,
            "user_metadata": {"full_name": "Test"},
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_extract_email_from_prompt():
    assert extract_email_from_text("Send report to Finance.Team@Nexora.com please") == "finance.team@nexora.com"
    assert extract_email_from_text("Send report to finance department") is None


def test_approval_sends_real_smtp_email_and_logs_delivery():
    settings = Settings(
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        groq_api_key="",
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_user="sender@gmail.com",
        smtp_password="fake-app-password",
        email_from="sender@gmail.com",
    )
    repo = InMemoryRepository()
    store = VectorStoreService(settings)
    email_service = EmailService(settings)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_vector_store] = lambda: store
    app.dependency_overrides[get_llm_service] = lambda: GroqLLMService(settings)
    app.dependency_overrides[get_email_service] = lambda: email_service

    client = TestClient(app)
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@nexora.com')}"}
    member_h = {"Authorization": f"Bearer {make_token('u-member', 'member@nexora.com')}"}

    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Nexora", "slug": "nexora"},
    ).json()["id"]
    client.get("/api/v1/auth/me", headers=member_h)
    client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=owner_h,
        json={"email": "member@nexora.com", "role": "member"},
    )

    conv_id = client.post(
        f"/api/v1/organizations/{org_id}/conversations",
        headers=member_h,
        json={"title": "Send Report"},
    ).json()["id"]
    msg_resp = client.post(
        f"/api/v1/organizations/{org_id}/conversations/{conv_id}/messages",
        headers=member_h,
        json={"content": "Prepare a report on November expenses and send email to cfo@nexora.com"},
    )
    assert msg_resp.status_code == 201
    approval_id = msg_resp.json()[1]["metadata"]["approval_id"]

    # Member blocked from approving/sending
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/approvals/{approval_id}/decide",
            headers=member_h,
            json={"decision": "approved"},
        ).status_code
        == 403
    )

    mock_smtp = MagicMock()
    mock_smtp.__enter__.return_value = mock_smtp
    with patch("app.services.email_service.smtplib.SMTP", return_value=mock_smtp):
        decided = client.post(
            f"/api/v1/organizations/{org_id}/approvals/{approval_id}/decide",
            headers=owner_h,
            json={"decision": "approved"},
        )

    assert decided.status_code == 200
    delivery = decided.json()["payload"]["email_delivery"]
    assert delivery["status"] == "sent"
    assert delivery["recipient"] == "cfo@nexora.com"
    mock_smtp.starttls.assert_called_once()
    mock_smtp.login.assert_called_once_with("sender@gmail.com", "fake-app-password")
    mock_smtp.send_message.assert_called_once()

    audit_logs = client.get(f"/api/v1/organizations/{org_id}/audit-logs", headers=owner_h).json()
    approval_log = next(a for a in audit_logs if a["action"] == "approval.approved")
    assert approval_log["details"]["email_delivery"]["status"] == "sent"


def test_unconfigured_smtp_does_not_crash():
    settings = Settings(
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        smtp_user="",
        smtp_password="",
    )
    res = EmailService(settings).send_email(
        to_email="test@example.com",
        subject="Hello",
        text_body="Body",
    )
    assert res["status"] == "not_configured"


def test_invite_sends_email_and_prevents_self_lockout():
    settings = Settings(
        supabase_url="",
        supabase_service_role_key="",
        supabase_jwt_secret=TEST_JWT_SECRET,
        groq_api_key="",
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_user="sender@gmail.com",
        smtp_password="fake app password",
        email_from="sender@gmail.com",
    )
    repo = InMemoryRepository()
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_email_service] = lambda: EmailService(settings)

    client = TestClient(app)
    owner_h = {"Authorization": f"Bearer {make_token('u-owner', 'owner@nexora.com')}"}
    org_id = client.post(
        "/api/v1/organizations",
        headers=owner_h,
        json={"name": "Nexora", "slug": "nexora"},
    ).json()["id"]

    mock_smtp = MagicMock()
    mock_smtp.__enter__.return_value = mock_smtp
    with patch("app.services.email_service.smtplib.SMTP", return_value=mock_smtp):
        inv = client.post(
            f"/api/v1/organizations/{org_id}/members",
            headers=owner_h,
            json={"email": "newbie@nexora.com", "full_name": "New User", "role": "member"},
        )
    assert inv.status_code == 201
    # Password spaces were stripped automatically!
    mock_smtp.login.assert_called_once_with("sender@gmail.com", "fakeapppassword")
    mock_smtp.send_message.assert_called_once()

    logs = client.get(f"/api/v1/organizations/{org_id}/audit-logs", headers=owner_h).json()
    inv_log = next(a for a in logs if a["action"] == "member.invited")
    assert inv_log["details"]["email_delivery"]["status"] == "sent"

    # Self-demotion and self-removal must be blocked (400)
    assert (
        client.patch(
            f"/api/v1/organizations/{org_id}/members/u-owner/role",
            headers=owner_h,
            json={"role": "member"},
        ).status_code
        == 400
    )
    assert (
        client.delete(
            f"/api/v1/organizations/{org_id}/members/u-owner",
            headers=owner_h,
        ).status_code
        == 400
    )

