"""Report Generation Agent — compiles research & analysis into structured business reports."""

from __future__ import annotations

from typing import Any

from app.services.llm import GroqLLMService


def _fmt_money(amount: float | int, currency: str = "INR") -> str:
    symbol = "₹" if currency.upper() == "INR" else f"{currency.upper()} "
    if float(amount).is_integer():
        return f"{symbol}{int(amount):,}"
    return f"{symbol}{amount:,.2f}"


class ReportAgent:
    name = "report"

    def __init__(self, llm: GroqLLMService | None = None) -> None:
        self.llm = llm

    async def run(
        self,
        *,
        user_query: str,
        research_results: dict[str, Any] | None = None,
        analysis_results: dict[str, Any] | None = None,
        currency: str = "INR",
    ) -> dict[str, Any]:
        research = research_results or {}
        analysis = analysis_results or {}
        citations: list[dict[str, Any]] = list(research.get("citations") or [])

        if analysis.get("ok") and analysis.get("dataset"):
            citations.append(
                {
                    "document": analysis["dataset"],
                    "page": None,
                    "section": f"{analysis.get('row_count', 0)} rows analyzed",
                }
            )

        sections: list[dict[str, str]] = []
        summary_parts: list[str] = []

        if analysis.get("ok"):
            cur = analysis.get("currency", currency)
            total_str = _fmt_money(analysis["total"], cur)
            flagged_count = analysis.get("flagged_count", 0)
            summary_parts.append(
                f"Total calculated amount is {total_str} across {analysis['row_count']} records "
                f"with {flagged_count} flagged item(s)."
            )
            sections.append(
                {
                    "heading": "2. Total Company Expenses",
                    "body": (
                        f"Total: {total_str} | Average: {_fmt_money(analysis['average'], cur)} | "
                        f"Min: {_fmt_money(analysis['min'], cur)} | Max: {_fmt_money(analysis['max'], cur)}."
                    ),
                }
            )
            if analysis.get("group_totals"):
                breakdown = ", ".join(
                    f"{k}: {_fmt_money(v, cur)}" for k, v in analysis["group_totals"].items()
                )
                sections.append(
                    {
                        "heading": "3. Department-wise Expenses",
                        "body": f"{breakdown}. Highest spend group: {analysis.get('highest_group')}.",
                    }
                )
            if analysis.get("flagged_records"):
                details = ", ".join(
                    f"{r['label']} ({_fmt_money(r['value'], cur)}, {r['group']})"
                    for r in analysis["flagged_records"]
                )
                sections.append(
                    {
                        "heading": "5. Unusual Spending & Outliers",
                        "body": f"Flagged {flagged_count} record(s) exceeding {analysis.get('threshold_reason')}: {details}.",
                    }
                )
            else:
                sections.append(
                    {
                        "heading": "5. Unusual Spending & Outliers",
                        "body": "No records exceeded the configured threshold.",
                    }
                )

        if research.get("grounded"):
            summary_parts.append("Policy evidence was retrieved and cited from company documents.")
            sections.append(
                {
                    "heading": "4. Policy Compliance",
                    "body": research.get("answer", ""),
                }
            )
        elif research:
            sections.append(
                {
                    "heading": "4. Policy Compliance",
                    "body": research.get(
                        "answer",
                        "I couldn't find sufficient information in the available company documents.",
                    ),
                }
            )

        summary = " ".join(summary_parts) or f"Structured report prepared for: {user_query}"
        sections.insert(0, {"heading": "Executive Summary", "body": summary})

        recommendations = (
            "Review flagged records with department leads and attach supporting receipts before final sign-off."
            if analysis.get("flagged_count", 0) > 0
            else "No policy breaches detected; archive report for audit records."
        )
        sections.append({"heading": "Recommendations", "body": recommendations})

        # Renumber dynamically so section numbers are always sequential (1, 2, 3, ...)
        numbered_sections = [
            {
                "heading": f"{idx}. {sec['heading'].split('. ', 1)[-1]}",
                "body": sec["body"],
            }
            for idx, sec in enumerate(sections, start=1)
        ]
        sections = numbered_sections

        title = (
            f"Expense & Policy Analysis Report ({analysis['dataset']})"
            if analysis.get("ok")
            else f"Workforce Report: {user_query[:60]}"
        )

        # Optional Groq refinement of Executive Summary when live key is configured
        llm_used = False
        if self.llm and self.llm.configured:
            try:
                resp = await self.llm.chat(
                    [
                        {
                            "role": "system",
                            "content": (
                                "Write a concise 2-sentence Executive Summary strictly from the provided "
                                "verified facts. Do NOT change any numbers or invent facts."
                            ),
                        },
                        {"role": "user", "content": summary},
                    ],
                    max_tokens=512,
                )
                summary = resp["content"].strip() or summary
                sections[0]["body"] = summary
                llm_used = True
            except Exception:  # pragma: no cover - fallback safely
                pass

        return {
            "agent": self.name,
            "title": title,
            "summary": summary,
            "sections": sections,
            "citations": citations,
            "format": "structured_json",
            "llm_used": llm_used,
        }

