"""Data Analyst Agent — deterministic Python calculations over structured CSV data.

Design principle (AgentOS PDF p. 13):
Never ask an LLM to mentally calculate totals or thresholds.
Python computes exact numbers; the LLM only explains them.
"""

from __future__ import annotations

import csv
import io
import re
import statistics
from typing import Any

_NUMERIC_HINTS = ("expense", "amount", "spend", "cost", "total", "value", "revenue", "sales", "price")
_GROUP_HINTS = ("department", "dept", "category", "team", "region")
_LABEL_HINTS = ("employee", "name", "person", "vendor", "item", "product")


def _parse_number(raw: Any) -> float | None:
    if raw is None:
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", str(raw).strip())
    if not cleaned or cleaned in ("-", ".", "-."):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _pick_column(headers: list[str], hints: tuple[str, ...]) -> str | None:
    lower_map = {h.lower().strip(): h for h in headers}
    for hint in hints:
        for low, orig in lower_map.items():
            if hint in low:
                return orig
    return None


def analyze_csv_text(
    csv_text: str,
    *,
    dataset_name: str = "dataset.csv",
    policy_threshold: float | None = None,
    currency: str = "INR",
) -> dict[str, Any]:
    """Deterministically analyze a CSV dataset and detect anomalies/policy breaches."""
    cleaned_csv = (csv_text or "").strip()
    if not cleaned_csv:
        return {
            "agent": "data_analyst",
            "dataset": dataset_name,
            "ok": False,
            "error": "No structured CSV data provided.",
        }

    reader = csv.DictReader(io.StringIO(cleaned_csv))
    headers = list(reader.fieldnames or [])
    rows = [r for r in reader if any((v or "").strip() for v in r.values())]

    if not headers or not rows:
        return {
            "agent": "data_analyst",
            "dataset": dataset_name,
            "ok": False,
            "error": "CSV dataset has no data rows.",
        }

    value_col = _pick_column(headers, _NUMERIC_HINTS)
    if not value_col:
        # Fallback: first column whose values are mostly numeric
        for h in headers:
            parsed = [_parse_number(r.get(h)) for r in rows]
            if parsed and sum(v is not None for v in parsed) >= max(1, len(rows) // 2):
                value_col = h
                break

    if not value_col:
        return {
            "agent": "data_analyst",
            "dataset": dataset_name,
            "ok": False,
            "error": f"No numeric column found in {dataset_name}.",
        }

    group_col = _pick_column(headers, _GROUP_HINTS)
    label_col = _pick_column(headers, _LABEL_HINTS) or headers[0]

    parsed_rows: list[dict[str, Any]] = []
    values: list[float] = []
    group_totals: dict[str, float] = {}

    for row in rows:
        val = _parse_number(row.get(value_col))
        if val is None:
            continue
        values.append(val)
        label = (row.get(label_col) or "").strip()
        group = (row.get(group_col) or "Unassigned").strip() if group_col else "All"
        group_totals[group] = round(group_totals.get(group, 0.0) + val, 2)
        parsed_rows.append({"label": label, "group": group, "value": val})

    if not values:
        return {
            "agent": "data_analyst",
            "dataset": dataset_name,
            "ok": False,
            "error": f"Column '{value_col}' contains no valid numbers.",
        }

    total = round(sum(values), 2)
    avg = round(statistics.mean(values), 2)
    median = round(statistics.median(values), 2)
    min_val = round(min(values), 2)
    max_val = round(max(values), 2)

    # Anomaly / policy breach detection
    if policy_threshold is not None:
        cutoff = float(policy_threshold)
        cutoff_reason = f"policy_threshold ({currency} {cutoff:,.2f})"
    elif len(values) >= 3:
        stdev = statistics.pstdev(values)
        cutoff = round(avg + 1.5 * stdev, 2)
        cutoff_reason = f"statistical_outlier (> mean + 1.5*sd = {currency} {cutoff:,.2f})"
    else:
        cutoff = max_val + 1
        cutoff_reason = "not_enough_rows"

    flagged = [
        r
        for r in parsed_rows
        if r["value"] > cutoff
    ]
    flagged.sort(key=lambda r: r["value"], reverse=True)

    highest_group = max(group_totals.items(), key=lambda kv: kv[1])[0] if group_totals else None

    return {
        "agent": "data_analyst",
        "dataset": dataset_name,
        "ok": True,
        "currency": currency,
        "columns": {
            "value": value_col,
            "group": group_col,
            "label": label_col,
        },
        "row_count": len(values),
        "total": total,
        "average": avg,
        "median": median,
        "min": min_val,
        "max": max_val,
        "group_totals": group_totals,
        "highest_group": highest_group,
        "threshold_used": cutoff if cutoff_reason != "not_enough_rows" else None,
        "threshold_reason": cutoff_reason,
        "flagged_count": len(flagged),
        "flagged_records": flagged,
    }


def extract_threshold_from_query(query: str) -> float | None:
    """Extract an optional numeric limit from natural language, e.g. '₹5,000' -> 5000.0."""
    match = re.search(
        r"(?:₹|rs\.?|inr|\$|above|over|exceed(?:ing|s)?|limit(?:\s+of)?|more\s+than)\s*([0-9][0-9,]*(?:\.[0-9]+)?)",
        query,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    return _parse_number(match.group(1))

