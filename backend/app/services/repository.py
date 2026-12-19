"""Data repository layer with strict multi-tenant scoping.

Provides:
- InMemoryRepository: used in automated tests and local dev before Supabase credentials are set.
- SupabaseRepository: backed by Supabase PostgreSQL (PostgREST) once .env is configured.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import uuid4

from supabase import Client

from app.core.security import OrgRole

DEFAULT_ORG_SETTINGS: dict[str, Any] = {
    "default_currency": "INR",
    "require_approval_for_emails": True,
}

DEFAULT_AGENT_CONFIG: dict[str, Any] = {
    "supervisor": {"enabled": True, "tools": ["plan_task", "delegate", "validate"]},
    "research": {
        "enabled": True,
        "tools": [
            "document_search",
            "vector_retriever",
            "keyword_search",
            "reranker",
            "citation_generator",
        ],
    },
    "data_analyst": {
        "enabled": True,
        "tools": [
            "read_csv",
            "read_excel",
            "execute_sql",
            "calculate_statistics",
            "detect_anomalies",
            "generate_charts",
        ],
    },
    "report": {"enabled": True, "tools": ["create_report", "format_citations"]},
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Repository(Protocol):
    backend_name: str

    # Users
    def get_user(self, user_id: str) -> dict[str, Any] | None: ...
    def get_user_by_email(self, email: str) -> dict[str, Any] | None: ...
    def upsert_user(self, user_id: str, email: str, full_name: str) -> dict[str, Any]: ...

    # Organizations
    def create_organization(self, name: str, slug: str, created_by: str) -> dict[str, Any]: ...
    def get_organization(self, org_id: str) -> dict[str, Any] | None: ...
    def get_organization_by_slug(self, slug: str) -> dict[str, Any] | None: ...
    def update_organization(self, org_id: str, updates: dict[str, Any]) -> dict[str, Any] | None: ...

    # Memberships
    def get_membership(self, org_id: str, user_id: str) -> dict[str, Any] | None: ...
    def list_user_memberships(self, user_id: str) -> list[dict[str, Any]]: ...
    def list_org_members(self, org_id: str) -> list[dict[str, Any]]: ...
    def add_membership(
        self, org_id: str, user_id: str, role: OrgRole, invited_by: str | None = None
    ) -> dict[str, Any]: ...
    def update_membership_role(self, org_id: str, user_id: str, role: OrgRole) -> dict[str, Any] | None: ...
    def remove_membership(self, org_id: str, user_id: str) -> bool: ...

    # Documents
    def list_documents(self, org_id: str, department: str | None = None) -> list[dict[str, Any]]: ...
    def get_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None: ...
    def create_document(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def update_document(self, org_id: str, doc_id: str, updates: dict[str, Any]) -> dict[str, Any] | None: ...
    def delete_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None: ...

    # Conversations & Messages
    def list_conversations(self, org_id: str, user_id: str, include_all: bool = False) -> list[dict[str, Any]]: ...
    def create_conversation(self, org_id: str, user_id: str, title: str) -> dict[str, Any]: ...
    def get_conversation(self, org_id: str, conversation_id: str) -> dict[str, Any] | None: ...
    def list_messages(self, org_id: str, conversation_id: str) -> list[dict[str, Any]]: ...
    def create_message(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    # Tasks & Agent Runs
    def list_tasks(self, org_id: str) -> list[dict[str, Any]]: ...
    def get_task(self, org_id: str, task_id: str) -> dict[str, Any] | None: ...
    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def update_task(self, org_id: str, task_id: str, updates: dict[str, Any]) -> dict[str, Any] | None: ...
    def list_agent_runs(self, org_id: str, task_id: str | None = None) -> list[dict[str, Any]]: ...
    def create_agent_run(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    # Approvals
    def list_approvals(self, org_id: str, status: str | None = None) -> list[dict[str, Any]]: ...
    def get_approval(self, org_id: str, approval_id: str) -> dict[str, Any] | None: ...
    def create_approval(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def update_approval(self, org_id: str, approval_id: str, updates: dict[str, Any]) -> dict[str, Any] | None: ...

    # Reports
    def list_reports(self, org_id: str) -> list[dict[str, Any]]: ...
    def get_report(self, org_id: str, report_id: str) -> dict[str, Any] | None: ...
    def create_report(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def delete_report(self, org_id: str, report_id: str) -> bool: ...

    # Memories
    def list_memories(self, org_id: str, user_id: str) -> list[dict[str, Any]]: ...
    def create_memory(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    # Audit Logs
    def create_audit_log(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def list_audit_logs(self, org_id: str, limit: int = 100) -> list[dict[str, Any]]: ...


class InMemoryRepository:
    """Tenant-isolated in-memory store for tests and zero-credential local dev."""

    backend_name = "memory"

    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.organizations: dict[str, dict[str, Any]] = {}
        self.memberships: dict[str, dict[str, Any]] = {}
        self.documents: dict[str, dict[str, Any]] = {}
        self.conversations: dict[str, dict[str, Any]] = {}
        self.messages: dict[str, dict[str, Any]] = {}
        self.tasks: dict[str, dict[str, Any]] = {}
        self.agent_runs: dict[str, dict[str, Any]] = {}
        self.approvals: dict[str, dict[str, Any]] = {}
        self.reports: dict[str, dict[str, Any]] = {}
        self.memories: dict[str, dict[str, Any]] = {}
        self.audit_logs: list[dict[str, Any]] = []

    # --- Users ---
    def get_user(self, user_id: str) -> dict[str, Any] | None:
        user = self.users.get(user_id)
        return deepcopy(user) if user else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        normalized = email.lower().strip()
        for user in self.users.values():
            if user["email"].lower() == normalized:
                return deepcopy(user)
        return None

    def upsert_user(self, user_id: str, email: str, full_name: str) -> dict[str, Any]:
        now = _now_iso()
        existing = self.users.get(user_id)
        if existing:
            existing["email"] = email.lower().strip()
            if full_name:
                existing["full_name"] = full_name
            existing["updated_at"] = now
            return deepcopy(existing)
        record = {
            "id": user_id,
            "email": email.lower().strip(),
            "full_name": full_name or email.split("@")[0],
            "avatar_url": None,
            "created_at": now,
            "updated_at": now,
        }
        self.users[user_id] = record
        return deepcopy(record)

    # --- Organizations ---
    def create_organization(self, name: str, slug: str, created_by: str) -> dict[str, Any]:
        now = _now_iso()
        org_id = str(uuid4())
        org = {
            "id": org_id,
            "name": name.strip(),
            "slug": slug.lower().strip(),
            "settings": deepcopy(DEFAULT_ORG_SETTINGS),
            "agent_config": deepcopy(DEFAULT_AGENT_CONFIG),
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }
        self.organizations[org_id] = org
        return deepcopy(org)

    def get_organization(self, org_id: str) -> dict[str, Any] | None:
        org = self.organizations.get(org_id)
        return deepcopy(org) if org else None

    def get_organization_by_slug(self, slug: str) -> dict[str, Any] | None:
        normalized = slug.lower().strip()
        for org in self.organizations.values():
            if org["slug"] == normalized:
                return deepcopy(org)
        return None

    def update_organization(self, org_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        org = self.organizations.get(org_id)
        if not org:
            return None
        for key, value in updates.items():
            org[key] = deepcopy(value)
        org["updated_at"] = _now_iso()
        return deepcopy(org)

    # --- Memberships ---
    def get_membership(self, org_id: str, user_id: str) -> dict[str, Any] | None:
        for m in self.memberships.values():
            if m["organization_id"] == org_id and m["user_id"] == user_id:
                return deepcopy(m)
        return None

    def list_user_memberships(self, user_id: str) -> list[dict[str, Any]]:
        results = []
        for m in self.memberships.values():
            if m["user_id"] == user_id:
                org = self.organizations.get(m["organization_id"])
                if org:
                    item = deepcopy(m)
                    item["organization_name"] = org["name"]
                    item["organization_slug"] = org["slug"]
                    results.append(item)
        return sorted(results, key=lambda r: r["created_at"])

    def list_org_members(self, org_id: str) -> list[dict[str, Any]]:
        results = []
        for m in self.memberships.values():
            if m["organization_id"] == org_id:
                user = self.users.get(m["user_id"], {})
                item = deepcopy(m)
                item["email"] = user.get("email", "")
                item["full_name"] = user.get("full_name", "")
                results.append(item)
        return sorted(results, key=lambda r: r["created_at"])

    def add_membership(
        self, org_id: str, user_id: str, role: OrgRole, invited_by: str | None = None
    ) -> dict[str, Any]:
        now = _now_iso()
        mem_id = str(uuid4())
        record = {
            "id": mem_id,
            "organization_id": org_id,
            "user_id": user_id,
            "role": role.value if isinstance(role, OrgRole) else role,
            "invited_by": invited_by,
            "created_at": now,
            "updated_at": now,
        }
        self.memberships[mem_id] = record
        return deepcopy(record)

    def update_membership_role(self, org_id: str, user_id: str, role: OrgRole) -> dict[str, Any] | None:
        for m in self.memberships.values():
            if m["organization_id"] == org_id and m["user_id"] == user_id:
                m["role"] = role.value if isinstance(role, OrgRole) else role
                m["updated_at"] = _now_iso()
                return deepcopy(m)
        return None

    def remove_membership(self, org_id: str, user_id: str) -> bool:
        for mem_id, m in list(self.memberships.items()):
            if m["organization_id"] == org_id and m["user_id"] == user_id:
                del self.memberships[mem_id]
                return True
        return False

    # --- Documents ---
    def list_documents(self, org_id: str, department: str | None = None) -> list[dict[str, Any]]:
        docs = [d for d in self.documents.values() if d["organization_id"] == org_id]
        if department:
            docs = [d for d in docs if d["department"].lower() == department.lower()]
        return deepcopy(sorted(docs, key=lambda d: d["created_at"], reverse=True))

    def get_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None:
        doc = self.documents.get(doc_id)
        if not doc or doc["organization_id"] != org_id:
            return None
        return deepcopy(doc)

    def create_document(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        doc_id = payload.get("id") or str(uuid4())
        record = {
            **deepcopy(payload),
            "id": doc_id,
            "created_at": now,
            "updated_at": now,
        }
        self.documents[doc_id] = record
        return deepcopy(record)

    def update_document(self, org_id: str, doc_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        doc = self.documents.get(doc_id)
        if not doc or doc["organization_id"] != org_id:
            return None
        for key, value in updates.items():
            doc[key] = deepcopy(value)
        doc["updated_at"] = _now_iso()
        return deepcopy(doc)

    def delete_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None:
        doc = self.documents.get(doc_id)
        if not doc or doc["organization_id"] != org_id:
            return None
        del self.documents[doc_id]
        return deepcopy(doc)

    # --- Conversations & Messages ---
    def list_conversations(self, org_id: str, user_id: str, include_all: bool = False) -> list[dict[str, Any]]:
        convs = [
            c
            for c in self.conversations.values()
            if c["organization_id"] == org_id and (include_all or c["user_id"] == user_id)
        ]
        return deepcopy(sorted(convs, key=lambda c: c["updated_at"], reverse=True))

    def create_conversation(self, org_id: str, user_id: str, title: str) -> dict[str, Any]:
        now = _now_iso()
        conv_id = str(uuid4())
        record = {
            "id": conv_id,
            "organization_id": org_id,
            "user_id": user_id,
            "title": title,
            "created_at": now,
            "updated_at": now,
        }
        self.conversations[conv_id] = record
        return deepcopy(record)

    def get_conversation(self, org_id: str, conversation_id: str) -> dict[str, Any] | None:
        conv = self.conversations.get(conversation_id)
        if not conv or conv["organization_id"] != org_id:
            return None
        return deepcopy(conv)

    def list_messages(self, org_id: str, conversation_id: str) -> list[dict[str, Any]]:
        msgs = [
            m
            for m in self.messages.values()
            if m["organization_id"] == org_id and m["conversation_id"] == conversation_id
        ]
        return deepcopy(sorted(msgs, key=lambda m: m["created_at"]))

    def create_message(self, payload: dict[str, Any]) -> dict[str, Any]:
        msg_id = str(uuid4())
        record = {**deepcopy(payload), "id": msg_id, "created_at": _now_iso()}
        self.messages[msg_id] = record
        conv = self.conversations.get(payload["conversation_id"])
        if conv and conv["organization_id"] == payload["organization_id"]:
            conv["updated_at"] = record["created_at"]
        return deepcopy(record)

    # --- Tasks & Agent Runs ---
    def list_tasks(self, org_id: str) -> list[dict[str, Any]]:
        tasks = [t for t in self.tasks.values() if t["organization_id"] == org_id]
        return deepcopy(sorted(tasks, key=lambda t: t["created_at"], reverse=True))

    def get_task(self, org_id: str, task_id: str) -> dict[str, Any] | None:
        task = self.tasks.get(task_id)
        if not task or task["organization_id"] != org_id:
            return None
        return deepcopy(task)

    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        task_id = str(uuid4())
        record = {
            **deepcopy(payload),
            "id": task_id,
            "created_at": now,
            "updated_at": now,
        }
        self.tasks[task_id] = record
        return deepcopy(record)

    def update_task(self, org_id: str, task_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        task = self.tasks.get(task_id)
        if not task or task["organization_id"] != org_id:
            return None
        for key, value in updates.items():
            task[key] = deepcopy(value)
        task["updated_at"] = _now_iso()
        return deepcopy(task)

    def list_agent_runs(self, org_id: str, task_id: str | None = None) -> list[dict[str, Any]]:
        runs = [r for r in self.agent_runs.values() if r["organization_id"] == org_id]
        if task_id:
            runs = [r for r in runs if r["task_id"] == task_id]
        return deepcopy(sorted(runs, key=lambda r: r["created_at"], reverse=True))

    def create_agent_run(self, payload: dict[str, Any]) -> dict[str, Any]:
        run_id = str(uuid4())
        record = {**deepcopy(payload), "id": run_id, "created_at": _now_iso()}
        self.agent_runs[run_id] = record
        return deepcopy(record)

    # --- Approvals ---
    def list_approvals(self, org_id: str, status: str | None = None) -> list[dict[str, Any]]:
        items = [a for a in self.approvals.values() if a["organization_id"] == org_id]
        if status:
            items = [a for a in items if a["status"] == status]
        return deepcopy(sorted(items, key=lambda a: a["created_at"], reverse=True))

    def get_approval(self, org_id: str, approval_id: str) -> dict[str, Any] | None:
        item = self.approvals.get(approval_id)
        if not item or item["organization_id"] != org_id:
            return None
        return deepcopy(item)

    def create_approval(self, payload: dict[str, Any]) -> dict[str, Any]:
        approval_id = str(uuid4())
        record = {**deepcopy(payload), "id": approval_id, "created_at": _now_iso()}
        self.approvals[approval_id] = record
        return deepcopy(record)

    def update_approval(self, org_id: str, approval_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        item = self.approvals.get(approval_id)
        if not item or item["organization_id"] != org_id:
            return None
        for key, value in updates.items():
            item[key] = deepcopy(value)
        return deepcopy(item)

    # --- Reports ---
    def list_reports(self, org_id: str) -> list[dict[str, Any]]:
        items = [r for r in self.reports.values() if r["organization_id"] == org_id]
        return deepcopy(sorted(items, key=lambda r: r["created_at"], reverse=True))

    def get_report(self, org_id: str, report_id: str) -> dict[str, Any] | None:
        item = self.reports.get(report_id)
        if not item or item["organization_id"] != org_id:
            return None
        return deepcopy(item)

    def create_report(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        report_id = str(uuid4())
        record = {**deepcopy(payload), "id": report_id, "created_at": now, "updated_at": now}
        self.reports[report_id] = record
        return deepcopy(record)

    def delete_report(self, org_id: str, report_id: str) -> bool:
        item = self.reports.get(report_id)
        if not item or item["organization_id"] != org_id:
            return False
        del self.reports[report_id]
        return True

    # --- Memories ---
    def list_memories(self, org_id: str, user_id: str) -> list[dict[str, Any]]:
        items = [
            m
            for m in self.memories.values()
            if m["organization_id"] == org_id and (m["scope"] == "organization" or m.get("user_id") == user_id)
        ]
        return deepcopy(sorted(items, key=lambda m: m["created_at"], reverse=True))

    def create_memory(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = _now_iso()
        mem_id = str(uuid4())
        record = {**deepcopy(payload), "id": mem_id, "created_at": now, "updated_at": now}
        self.memories[mem_id] = record
        return deepcopy(record)

    # --- Audit Logs ---
    def create_audit_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        record = {
            **deepcopy(payload),
            "id": str(uuid4()),
            "created_at": _now_iso(),
        }
        self.audit_logs.append(record)
        return deepcopy(record)

    def list_audit_logs(self, org_id: str, limit: int = 100) -> list[dict[str, Any]]:
        logs = [log for log in self.audit_logs if log["organization_id"] == org_id]
        return deepcopy(sorted(logs, key=lambda x: x["created_at"], reverse=True)[:limit])


class SupabaseRepository:
    """Supabase PostgreSQL repository. Every query explicitly scopes by organization_id."""

    backend_name = "supabase"

    def __init__(self, client: Client) -> None:
        self.client = client

    @staticmethod
    def _first(resp: Any) -> dict[str, Any] | None:
        data = resp.data or []
        return data[0] if data else None

    # --- Users ---
    def get_user(self, user_id: str) -> dict[str, Any] | None:
        return self._first(self.client.table("users").select("*").eq("id", user_id).limit(1).execute())

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("users").select("*").eq("email", email.lower().strip()).limit(1).execute()
        )

    def upsert_user(self, user_id: str, email: str, full_name: str) -> dict[str, Any]:
        resp = (
            self.client.table("users")
            .upsert({"id": user_id, "email": email.lower().strip(), "full_name": full_name})
            .execute()
        )
        return resp.data[0]

    # --- Organizations ---
    def create_organization(self, name: str, slug: str, created_by: str) -> dict[str, Any]:
        resp = (
            self.client.table("organizations")
            .insert({"name": name.strip(), "slug": slug.lower().strip(), "created_by": created_by})
            .execute()
        )
        return resp.data[0]

    def get_organization(self, org_id: str) -> dict[str, Any] | None:
        return self._first(self.client.table("organizations").select("*").eq("id", org_id).limit(1).execute())

    def get_organization_by_slug(self, slug: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("organizations").select("*").eq("slug", slug.lower().strip()).limit(1).execute()
        )

    def update_organization(self, org_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return self._first(self.client.table("organizations").update(updates).eq("id", org_id).execute())

    # --- Memberships ---
    def get_membership(self, org_id: str, user_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("organization_members")
            .select("*")
            .eq("organization_id", org_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

    def list_user_memberships(self, user_id: str) -> list[dict[str, Any]]:
        resp = (
            self.client.table("organization_members")
            .select("*, organizations(name, slug)")
            .eq("user_id", user_id)
            .execute()
        )
        results = []
        for row in resp.data or []:
            org = row.pop("organizations", None) or {}
            row["organization_name"] = org.get("name", "")
            row["organization_slug"] = org.get("slug", "")
            results.append(row)
        return results

    def list_org_members(self, org_id: str) -> list[dict[str, Any]]:
        resp = (
            self.client.table("organization_members")
            .select("*, users(email, full_name)")
            .eq("organization_id", org_id)
            .order("created_at")
            .execute()
        )
        results = []
        for row in resp.data or []:
            user = row.pop("users", None) or {}
            row["email"] = user.get("email", "")
            row["full_name"] = user.get("full_name", "")
            results.append(row)
        return results

    def add_membership(
        self, org_id: str, user_id: str, role: OrgRole, invited_by: str | None = None
    ) -> dict[str, Any]:
        resp = (
            self.client.table("organization_members")
            .insert(
                {
                    "organization_id": org_id,
                    "user_id": user_id,
                    "role": role.value if isinstance(role, OrgRole) else role,
                    "invited_by": invited_by,
                }
            )
            .execute()
        )
        return resp.data[0]

    def update_membership_role(self, org_id: str, user_id: str, role: OrgRole) -> dict[str, Any] | None:
        return self._first(
            self.client.table("organization_members")
            .update({"role": role.value if isinstance(role, OrgRole) else role})
            .eq("organization_id", org_id)
            .eq("user_id", user_id)
            .execute()
        )

    def remove_membership(self, org_id: str, user_id: str) -> bool:
        resp = (
            self.client.table("organization_members")
            .delete()
            .eq("organization_id", org_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(resp.data)

    # --- Documents ---
    def list_documents(self, org_id: str, department: str | None = None) -> list[dict[str, Any]]:
        query = self.client.table("documents").select("*").eq("organization_id", org_id)
        if department:
            query = query.eq("department", department)
        return query.order("created_at", desc=True).execute().data or []

    def get_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("documents")
            .select("*")
            .eq("organization_id", org_id)
            .eq("id", doc_id)
            .limit(1)
            .execute()
        )

    def create_document(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("documents").insert(payload).execute().data[0]

    def update_document(self, org_id: str, doc_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return self._first(
            self.client.table("documents")
            .update(updates)
            .eq("organization_id", org_id)
            .eq("id", doc_id)
            .execute()
        )

    def delete_document(self, org_id: str, doc_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("documents")
            .delete()
            .eq("organization_id", org_id)
            .eq("id", doc_id)
            .execute()
        )

    # --- Conversations & Messages ---
    def list_conversations(self, org_id: str, user_id: str, include_all: bool = False) -> list[dict[str, Any]]:
        query = self.client.table("conversations").select("*").eq("organization_id", org_id)
        if not include_all:
            query = query.eq("user_id", user_id)
        return query.order("updated_at", desc=True).execute().data or []

    def create_conversation(self, org_id: str, user_id: str, title: str) -> dict[str, Any]:
        return (
            self.client.table("conversations")
            .insert({"organization_id": org_id, "user_id": user_id, "title": title})
            .execute()
            .data[0]
        )

    def get_conversation(self, org_id: str, conversation_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("conversations")
            .select("*")
            .eq("organization_id", org_id)
            .eq("id", conversation_id)
            .limit(1)
            .execute()
        )

    def list_messages(self, org_id: str, conversation_id: str) -> list[dict[str, Any]]:
        return (
            self.client.table("messages")
            .select("*")
            .eq("organization_id", org_id)
            .eq("conversation_id", conversation_id)
            .order("created_at")
            .execute()
            .data
            or []
        )

    def create_message(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("messages").insert(payload).execute().data[0]

    # --- Tasks & Agent Runs ---
    def list_tasks(self, org_id: str) -> list[dict[str, Any]]:
        return (
            self.client.table("tasks")
            .select("*")
            .eq("organization_id", org_id)
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )

    def get_task(self, org_id: str, task_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("tasks")
            .select("*")
            .eq("organization_id", org_id)
            .eq("id", task_id)
            .limit(1)
            .execute()
        )

    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("tasks").insert(payload).execute().data[0]

    def update_task(self, org_id: str, task_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return self._first(
            self.client.table("tasks")
            .update(updates)
            .eq("organization_id", org_id)
            .eq("id", task_id)
            .execute()
        )

    def list_agent_runs(self, org_id: str, task_id: str | None = None) -> list[dict[str, Any]]:
        query = self.client.table("agent_runs").select("*").eq("organization_id", org_id)
        if task_id:
            query = query.eq("task_id", task_id)
        return query.order("created_at", desc=True).execute().data or []

    def create_agent_run(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("agent_runs").insert(payload).execute().data[0]

    # --- Approvals ---
    def list_approvals(self, org_id: str, status: str | None = None) -> list[dict[str, Any]]:
        query = self.client.table("approvals").select("*").eq("organization_id", org_id)
        if status:
            query = query.eq("status", status)
        return query.order("created_at", desc=True).execute().data or []

    def get_approval(self, org_id: str, approval_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("approvals")
            .select("*")
            .eq("organization_id", org_id)
            .eq("id", approval_id)
            .limit(1)
            .execute()
        )

    def create_approval(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("approvals").insert(payload).execute().data[0]

    def update_approval(self, org_id: str, approval_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return self._first(
            self.client.table("approvals")
            .update(updates)
            .eq("organization_id", org_id)
            .eq("id", approval_id)
            .execute()
        )

    # --- Reports ---
    def list_reports(self, org_id: str) -> list[dict[str, Any]]:
        return (
            self.client.table("reports")
            .select("*")
            .eq("organization_id", org_id)
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )

    def get_report(self, org_id: str, report_id: str) -> dict[str, Any] | None:
        return self._first(
            self.client.table("reports")
            .select("*")
            .eq("organization_id", org_id)
            .eq("id", report_id)
            .limit(1)
            .execute()
        )

    def create_report(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("reports").insert(payload).execute().data[0]

    def delete_report(self, org_id: str, report_id: str) -> bool:
        resp = (
            self.client.table("reports")
            .delete()
            .eq("organization_id", org_id)
            .eq("id", report_id)
            .execute()
        )
        return bool(resp.data)

    # --- Memories ---
    def list_memories(self, org_id: str, user_id: str) -> list[dict[str, Any]]:
        resp = (
            self.client.table("memories")
            .select("*")
            .eq("organization_id", org_id)
            .or_(f"scope.eq.organization,user_id.eq.{user_id}")
            .order("created_at", desc=True)
            .execute()
        )
        return resp.data or []

    def create_memory(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("memories").insert(payload).execute().data[0]

    # --- Audit Logs ---
    def create_audit_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.client.table("audit_logs").insert(payload).execute().data[0]

    def list_audit_logs(self, org_id: str, limit: int = 100) -> list[dict[str, Any]]:
        return (
            self.client.table("audit_logs")
            .select("*")
            .eq("organization_id", org_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
            .data
            or []
        )

