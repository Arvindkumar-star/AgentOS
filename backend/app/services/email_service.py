"""Gmail / SMTP email delivery service using Python stdlib smtplib."""

from __future__ import annotations

import html
import re
import smtplib
from email.message import EmailMessage
from typing import Any

from app.core.config import Settings

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def extract_email_from_text(text: str) -> str | None:
    """Extract the first valid email address from a natural-language prompt."""
    match = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text or "")
    return match.group(0).lower() if match else None


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match((email or "").strip()))


def format_report_email(
    *,
    org_name: str,
    report: dict[str, Any] | None,
    fallback_description: str,
) -> tuple[str, str, str]:
    """Return (subject, plain_text_body, html_body) with strictly escaped HTML."""
    if not report:
        subject = f"[{org_name}] AgentOS Notification"
        text = f"{fallback_description}\n\n— Sent via AgentOS"
        html_body = (
            f"<div style='font-family:system-ui,sans-serif;color:#0f172a;max-width:680px'>"
            f"<h2 style='color:#4f46e5'>{html.escape(org_name)} &middot; AgentOS</h2>"
            f"<p>{html.escape(fallback_description)}</p>"
            f"</div>"
        )
        return subject, text, html_body

    title = report.get("title") or "AgentOS Business Report"
    summary = report.get("summary") or ""
    sections = report.get("sections") or []
    citations = report.get("citations") or []

    subject = f"[{org_name}] {title}"
    text_lines = [title, f"Organization: {org_name}", "", summary, ""]
    html_sections = []

    for sec in sections:
        heading = sec.get("heading", "")
        body = sec.get("body", "")
        text_lines.extend([heading, body, ""])
        html_sections.append(
            f"<section style='margin-bottom:16px'>"
            f"<h3 style='margin:0 0 4px;font-size:15px;color:#1e293b'>{html.escape(heading)}</h3>"
            f"<p style='margin:0;font-size:13.5px;color:#334155'>{html.escape(body)}</p>"
            f"</section>"
        )

    citations_html = ""
    if citations:
        text_lines.append("Supporting Sources:")
        li_items = []
        for c in citations:
            page = f" (p.{c['page']})" if c.get("page") else ""
            text_lines.append(f"- {c.get('document', 'source')}{page}")
            li_items.append(f"<li><strong>{html.escape(str(c.get('document', 'source')))}</strong>{html.escape(page)}</li>")
        citations_html = (
            "<hr style='border:none;border-top:1px solid #cbd5e1;margin:20px 0'/>"
            "<p style='font-size:12px;color:#475569;margin:0 0 6px'><strong>Supporting Sources</strong></p>"
            f"<ul style='font-size:12.5px;color:#334155;margin:0;padding-left:18px'>{''.join(li_items)}</ul>"
        )

    text_lines.append("\n— Sent via AgentOS (approved by organization administrator)")
    html_body = (
        "<div style='font-family:system-ui,-apple-system,sans-serif;color:#0f172a;max-width:720px;margin:0 auto'>"
        f"<p style='font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#4f46e5;font-weight:600;margin:0 0 4px'>{html.escape(org_name)} &middot; AgentOS Report</p>"
        f"<h1 style='font-size:21px;margin:0 0 12px'>{html.escape(title)}</h1>"
        f"<div style='background:#f8fafc;border-left:4px solid #4f46e5;padding:12px 16px;border-radius:6px;margin-bottom:18px;font-size:13.5px'>{html.escape(summary)}</div>"
        f"{''.join(html_sections)}"
        f"{citations_html}"
        "<p style='margin-top:24px;font-size:11px;color:#94a3b8'>Sent via AgentOS after human-in-the-loop administrator approval.</p>"
        "</div>"
    )
    return subject, "\n".join(text_lines), html_body


def format_invite_email(
    *,
    org_name: str,
    inviter_name: str,
    role: str,
    app_url: str,
) -> tuple[str, str, str]:
    """Return (subject, plain_text_body, html_body) for a team member invite."""
    subject = f"You've been invited to join {org_name} on AgentOS"
    text_body = (
        f"Hello,\n\n"
        f"{inviter_name} has invited you to join {org_name} on AgentOS with the role '{role}'.\n\n"
        f"Get started here: {app_url}\n\n"
        f"If you do not have an account yet, sign up using this same email address to access your workspace.\n\n"
        f"— AgentOS Team"
    )
    html_body = (
        "<div style='font-family:system-ui,-apple-system,sans-serif;color:#0f172a;max-width:600px;margin:0 auto'>"
        f"<p style='font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:#4f46e5;font-weight:600;margin:0 0 6px'>{html.escape(org_name)} &middot; AgentOS</p>"
        f"<h2 style='margin:0 0 12px;font-size:20px'>You're invited to join {html.escape(org_name)}</h2>"
        f"<p style='font-size:14px;color:#334155;line-height:1.6'>"
        f"<strong>{html.escape(inviter_name)}</strong> has invited you to collaborate in "
        f"<strong>{html.escape(org_name)}</strong> on AgentOS with the role "
        f"<code style='background:#eef2ff;color:#4338ca;padding:2px 6px;border-radius:4px'>{html.escape(role)}</code>."
        f"</p>"
        f"<p style='margin:22px 0'>"
        f"<a href='{html.escape(app_url)}' style='display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;padding:10px 18px;border-radius:8px;font-size:14px;font-weight:600'>Open AgentOS Workspace</a>"
        f"</p>"
        "<p style='font-size:12.5px;color:#64748b'>If you don't have an account yet, sign up with this exact email address to access the organization workspace.</p>"
        "</div>"
    )
    return subject, text_body, html_body


class EmailService:
    def __init__(self, settings: Settings) -> None:
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.user = settings.smtp_user
        # Google App Passwords are often copied with spaces (xxxx xxxx xxxx xxxx)
        self.password = settings.smtp_password.replace(" ", "").strip()
        self.from_email = settings.email_from or settings.smtp_user
        self.configured = settings.email_configured

    def send_email(
        self,
        *,
        to_email: str,
        subject: str,
        text_body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        recipient = (to_email or "").strip()
        if not self.configured:
            return {
                "status": "not_configured",
                "recipient": recipient or None,
                "message": "SMTP credentials (SMTP_USER / SMTP_PASSWORD) are not configured in backend/.env yet.",
            }
        if not is_valid_email(recipient):
            return {
                "status": "failed",
                "recipient": recipient or None,
                "error": "Please provide a valid recipient email address.",
            }

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.from_email
        msg["To"] = recipient
        msg.set_content(text_body)
        if html_body:
            msg.add_alternative(html_body, subtype="html")

        try:
            with smtplib.SMTP(self.host, self.port, timeout=20) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.user, self.password)
                server.send_message(msg)
            return {
                "status": "sent",
                "recipient": recipient,
                "subject": subject,
                "message": f"Email sent successfully to {recipient}.",
            }
        except Exception as exc:
            return {
                "status": "failed",
                "recipient": recipient,
                "error": f"SMTP delivery failed: {exc}",
            }

