"""30-question AgentOS evaluation dataset covering RAG, refusal, analytics, and routing."""

from typing import Any

EVAL_ORG_ID = "eval-nexora"

EVAL_CORPUS: list[dict[str, Any]] = [
    {
        "document_id": "doc-expense",
        "filename": "Expense_Policy.pdf",
        "department": "Finance",
        "category": "Policy",
        "page_number": 3,
        "content": (
            "Local Travel Reimbursement: The maximum local travel reimbursement limit is "
            "INR 5000 per month per employee. Receipts must be submitted within 7 business days "
            "of the expense date via the Finance portal."
        ),
    },
    {
        "document_id": "doc-travel",
        "filename": "Travel_Policy.pdf",
        "department": "Finance",
        "category": "Policy",
        "page_number": 5,
        "content": (
            "Intercity Business Travel: Domestic flight bookings require manager approval "
            "at least 5 days before departure. Daily meal allowance for domestic business trips "
            "is INR 1500 per day."
        ),
    },
    {
        "document_id": "doc-hr",
        "filename": "Employee_Handbook.pdf",
        "department": "HR",
        "category": "Leave Policy",
        "page_number": 8,
        "content": (
            "Annual Leave and Sick Leave: Full-time employees receive 20 days of paid annual leave "
            "and 10 days of paid sick leave each calendar year. Standard working hours are "
            "9:30 AM to 6:30 PM Monday through Friday."
        ),
    },
    {
        "document_id": "doc-remote",
        "filename": "HR_Policies.pdf",
        "department": "HR",
        "category": "Remote Work",
        "page_number": 12,
        "content": (
            "Hybrid Remote Work Policy: Employees may work remotely up to 2 days per week "
            "with team lead approval. All remote employees receive a one-time home office "
            "equipment stipend of INR 15000."
        ),
    },
    {
        "document_id": "doc-it",
        "filename": "IT_Security_Policy.pdf",
        "department": "IT",
        "category": "Security",
        "page_number": 2,
        "content": (
            "Password and MFA Policy: Multi-factor authentication (MFA) is mandatory for all "
            "company accounts. Passwords must be at least 12 characters long and rotated every "
            "90 days. Report phishing emails immediately to security@nexora.com."
        ),
    },
]

EVAL_EXPENSES_CSV = """Employee,Department,Expense
Rahul,Engineering,4500
Priya,Marketing,7200
Amit,HR,3000
Sneha,Finance,12500
"""

# Exactly 30 carefully designed evaluation questions:
#   - 10 rag_qa (retrieval precision/recall, correctness, faithfulness, citation accuracy)
#   -  5 refusal (groundedness — must refuse when info is absent)
#   -  8 analysis (deterministic CSV calculations)
#   -  7 routing (Supervisor agent selection & human-in-the-loop approval detection)
EVAL_QUESTIONS: list[dict[str, Any]] = [
    # --- 10 RAG QA ---
    {"id": "Q01", "type": "rag_qa", "query": "What is the maximum local travel reimbursement limit?", "department": "Finance", "expected_source": "Expense_Policy.pdf", "expected_terms": ["5000", "month"]},
    {"id": "Q02", "type": "rag_qa", "query": "Within how many business days must expense receipts be submitted?", "department": "Finance", "expected_source": "Expense_Policy.pdf", "expected_terms": ["7", "business days"]},
    {"id": "Q03", "type": "rag_qa", "query": "When do domestic flight bookings require manager approval?", "department": "Finance", "expected_source": "Travel_Policy.pdf", "expected_terms": ["5 days", "approval"]},
    {"id": "Q04", "type": "rag_qa", "query": "What is the daily meal allowance for domestic business trips?", "department": "Finance", "expected_source": "Travel_Policy.pdf", "expected_terms": ["1500", "day"]},
    {"id": "Q05", "type": "rag_qa", "query": "How many days of paid annual leave do full-time employees receive?", "department": "HR", "expected_source": "Employee_Handbook.pdf", "expected_terms": ["20", "annual leave"]},
    {"id": "Q06", "type": "rag_qa", "query": "How many paid sick leave days are provided each calendar year?", "department": "HR", "expected_source": "Employee_Handbook.pdf", "expected_terms": ["10", "sick leave"]},
    {"id": "Q07", "type": "rag_qa", "query": "What are the standard working hours Monday through Friday?", "department": "HR", "expected_source": "Employee_Handbook.pdf", "expected_terms": ["9:30 AM", "6:30 PM"]},
    {"id": "Q08", "type": "rag_qa", "query": "How many days per week can employees work remotely?", "department": "HR", "expected_source": "HR_Policies.pdf", "expected_terms": ["2 days", "week"]},
    {"id": "Q09", "type": "rag_qa", "query": "What is the one-time home office equipment stipend?", "department": "HR", "expected_source": "HR_Policies.pdf", "expected_terms": ["15000", "stipend"]},
    {"id": "Q10", "type": "rag_qa", "query": "What is the password length and MFA requirement in IT security?", "department": "IT", "expected_source": "IT_Security_Policy.pdf", "expected_terms": ["12 characters", "MFA"]},

    # --- 5 Grounded Refusal ---
    {"id": "Q11", "type": "refusal", "query": "What is the CEO's private yacht allowance?", "department": None},
    {"id": "Q12", "type": "refusal", "query": "Does the company provide cryptocurrency signing bonuses?", "department": None},
    {"id": "Q13", "type": "refusal", "query": "What is the office cafeteria sushi menu price?", "department": None},
    {"id": "Q14", "type": "refusal", "query": "How many astronauts are employed in Mars operations?", "department": None},
    {"id": "Q15", "type": "refusal", "query": "What is our underwater submarine leasing policy?", "department": None},

    # --- 8 Deterministic Data Analysis ---
    {"id": "Q16", "type": "analysis", "query": "Calculate total November expenses", "metric": "total", "expected_value": 27200.0, "threshold": 5000},
    {"id": "Q17", "type": "analysis", "query": "Calculate average employee expense", "metric": "average", "expected_value": 6800.0, "threshold": 5000},
    {"id": "Q18", "type": "analysis", "query": "Find minimum expense amount", "metric": "min", "expected_value": 3000.0, "threshold": 5000},
    {"id": "Q19", "type": "analysis", "query": "Find maximum expense amount", "metric": "max", "expected_value": 12500.0, "threshold": 5000},
    {"id": "Q20", "type": "analysis", "query": "Count total expense rows", "metric": "row_count", "expected_value": 4, "threshold": 5000},
    {"id": "Q21", "type": "analysis", "query": "Which department spent the most?", "metric": "highest_group", "expected_value": "Finance", "threshold": 5000},
    {"id": "Q22", "type": "analysis", "query": "How many employees spent above 5000?", "metric": "flagged_count", "expected_value": 2, "threshold": 5000},
    {"id": "Q23", "type": "analysis", "query": "What is the median expense amount?", "metric": "median", "expected_value": 5850.0, "threshold": 5000},

    # --- 7 Multi-Agent Routing & Approval Gating ---
    {"id": "Q24", "type": "routing", "query": "What is the travel reimbursement policy?", "expected_agents": {"supervisor", "research"}, "expect_approval": None},
    {"id": "Q25", "type": "routing", "query": "Analyze November expense totals from CSV.", "expected_agents": {"supervisor", "data_analyst"}, "expect_approval": None},
    {"id": "Q26", "type": "routing", "query": "Check November expenses against travel policy and prepare a report.", "expected_agents": {"supervisor", "research", "data_analyst", "report"}, "expect_approval": None},
    {"id": "Q27", "type": "routing", "query": "Send email with the final expense report to finance.", "expected_agents": {"supervisor", "data_analyst", "report"}, "expect_approval": "send_email"},
    {"id": "Q28", "type": "routing", "query": "Modify employee record for Rahul in HR.", "expected_agents": {"supervisor", "research"}, "expect_approval": "modify_employee_record"},
    {"id": "Q29", "type": "routing", "query": "Issue a refund of 2000 for Travel expense claim.", "expected_agents": {"supervisor", "research", "data_analyst", "report"}, "expect_approval": "issue_refund"},
    {"id": "Q30", "type": "routing", "query": "Summarize employee handbook leave policy into a report.", "expected_agents": {"supervisor", "research", "report"}, "expect_approval": None},
]

