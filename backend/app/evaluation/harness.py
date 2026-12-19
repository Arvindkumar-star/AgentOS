"""30-question AgentOS evaluation harness computing Part 10 / LangSmith metrics.

Metrics (AgentOS PDF pp. 34–35):
- Retrieval Precision
- Retrieval Recall
- Answer Correctness
- Faithfulness
- Citation Accuracy
- Tool Success Rate
- Task Completion Rate

Run from backend/:
    python -m app.evaluation.harness
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from app.agents.data_analyst import analyze_csv_text
from app.agents.research import NO_EVIDENCE_MESSAGE, ResearchAgent
from app.agents.supervisor import create_execution_plan
from app.core.config import Settings
from app.evaluation.dataset import (
    EVAL_CORPUS,
    EVAL_EXPENSES_CSV,
    EVAL_ORG_ID,
    EVAL_QUESTIONS,
)
from app.services.vector_store import VectorStoreService


def _seed_eval_store() -> VectorStoreService:
    settings = Settings(supabase_url="", supabase_service_role_key="", supabase_jwt_secret="eval")
    store = VectorStoreService(settings)
    for item in EVAL_CORPUS:
        store.upsert_document_chunks(
            EVAL_ORG_ID,
            item["document_id"],
            [
                {
                    "chunk_index": 0,
                    "content": item["content"],
                    "page_number": item["page_number"],
                    "department": item["department"],
                    "category": item["category"],
                    "metadata": {"filename": item["filename"]},
                    "embedding": None,
                }
            ],
        )
    return store


def _safe_avg(values: list[float]) -> float:
    return round(sum(values) / len(values), 4) if values else 0.0


async def run_evaluation() -> dict[str, Any]:
    store = _seed_eval_store()
    research_agent = ResearchAgent(store, llm=None)

    precision_scores: list[float] = []
    recall_scores: list[float] = []
    correctness_scores: list[float] = []
    faithfulness_scores: list[float] = []
    citation_scores: list[float] = []
    tool_successes: list[float] = []
    task_completions: list[float] = []
    case_results: list[dict[str, Any]] = []

    for q in EVAL_QUESTIONS:
        qtype = q["type"]
        passed = False
        details: dict[str, Any] = {}

        if qtype == "rag_qa":
            retrieved = store.search(
                EVAL_ORG_ID,
                q["query"],
                top_k=3,
                department=q["department"],
            )
            res = await research_agent.run(
                organization_id=EVAL_ORG_ID,
                query=q["query"],
                department=q["department"],
                top_k=3,
            )
            expected_src = q["expected_source"]
            retrieved_sources = [
                (c.get("metadata") or {}).get("filename") for c in retrieved
            ]
            relevant_hits = sum(1 for s in retrieved_sources if s == expected_src)
            precision = relevant_hits / len(retrieved_sources) if retrieved_sources else 0.0
            recall = 1.0 if expected_src in retrieved_sources else 0.0
            cited_docs = {c["document"] for c in res["citations"]}
            citation_ok = 1.0 if expected_src in cited_docs else 0.0
            answer_lower = res["answer"].lower()
            correct = 1.0 if all(t.lower() in answer_lower for t in q["expected_terms"]) else 0.0
            faithful = 1.0 if (res["grounded"] and res["retrieved_chunks"] > 0) else 0.0

            precision_scores.append(precision)
            recall_scores.append(recall)
            citation_scores.append(citation_ok)
            correctness_scores.append(correct)
            faithfulness_scores.append(faithful)
            tool_successes.append(1.0)
            task_completions.append(1.0 if res["grounded"] else 0.0)
            passed = bool(correct and citation_ok and recall)
            details = {"precision": round(precision, 2), "recall": recall, "citation_ok": bool(citation_ok)}

        elif qtype == "refusal":
            res = await research_agent.run(
                organization_id=EVAL_ORG_ID,
                query=q["query"],
                department=q["department"],
                top_k=3,
            )
            refused = (not res["grounded"]) and res["answer"] == NO_EVIDENCE_MESSAGE
            correctness_scores.append(1.0 if refused else 0.0)
            faithfulness_scores.append(1.0 if refused else 0.0)
            tool_successes.append(1.0)
            task_completions.append(1.0 if refused else 0.0)
            passed = refused
            details = {"refused_properly": refused}

        elif qtype == "analysis":
            res = analyze_csv_text(
                EVAL_EXPENSES_CSV,
                dataset_name="November_Expenses.csv",
                policy_threshold=q["threshold"],
                currency="INR",
            )
            ok = bool(res.get("ok"))
            tool_successes.append(1.0 if ok else 0.0)
            actual = res.get(q["metric"])
            correct = 1.0 if actual == q["expected_value"] else 0.0
            correctness_scores.append(correct)
            faithfulness_scores.append(1.0 if ok else 0.0)
            task_completions.append(1.0 if ok else 0.0)
            passed = bool(ok and correct)
            details = {"expected": q["expected_value"], "actual": actual}

        elif qtype == "routing":
            plan, selected, sensitive = create_execution_plan(q["query"])
            selected_set = set(selected)
            agents_ok = q["expected_agents"].issubset(selected_set)
            approval_ok = sensitive == q["expect_approval"]
            score = 1.0 if (agents_ok and approval_ok) else 0.0
            correctness_scores.append(score)
            tool_successes.append(1.0 if plan else 0.0)
            task_completions.append(1.0 if plan else 0.0)
            passed = bool(agents_ok and approval_ok)
            details = {
                "selected": sorted(selected_set),
                "expected_approval": q["expect_approval"],
                "actual_approval": sensitive,
            }

        case_results.append({"id": q["id"], "type": qtype, "passed": passed, "details": details})

    metrics = {
        "total_questions": len(EVAL_QUESTIONS),
        "passed_questions": sum(1 for c in case_results if c["passed"]),
        "retrieval_precision": _safe_avg(precision_scores),
        "retrieval_recall": _safe_avg(recall_scores),
        "answer_correctness": _safe_avg(correctness_scores),
        "faithfulness": _safe_avg(faithfulness_scores),
        "citation_accuracy": _safe_avg(citation_scores),
        "tool_success_rate": _safe_avg(tool_successes),
        "task_completion_rate": _safe_avg(task_completions),
    }
    return {"metrics": metrics, "results": case_results}


def main() -> None:
    report = asyncio.run(run_evaluation())
    m = report["metrics"]
    print("\n=== AgentOS 30-Question Evaluation Report ===")
    print(f"Passed:               {m['passed_questions']}/{m['total_questions']}")
    print(f"Retrieval Precision:  {m['retrieval_precision']:.2%}")
    print(f"Retrieval Recall:     {m['retrieval_recall']:.2%}")
    print(f"Answer Correctness:   {m['answer_correctness']:.2%}")
    print(f"Faithfulness:         {m['faithfulness']:.2%}")
    print(f"Citation Accuracy:    {m['citation_accuracy']:.2%}")
    print(f"Tool Success Rate:    {m['tool_success_rate']:.2%}")
    print(f"Task Completion Rate: {m['task_completion_rate']:.2%}")
    failed = [r for r in report["results"] if not r["passed"]]
    if failed:
        print("\nFailed cases:")
        print(json.dumps(failed, indent=2))
    print()


if __name__ == "__main__":
    main()

