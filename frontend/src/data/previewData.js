// Illustrative Preview Mode data matching the AgentOS PDF (Nexora Technologies).
// Automatically replaced by live Supabase + FastAPI data once .env keys are configured.

export const PREVIEW_ORG = {
  id: 'preview-nexora',
  name: 'Nexora Technologies',
  slug: 'nexora',
  settings: { default_currency: 'INR', require_approval_for_emails: true },
  agent_config: {
    supervisor: { enabled: true, tools: ['plan_task', 'delegate', 'validate'] },
    research: {
      enabled: true,
      tools: ['document_search', 'vector_retriever', 'keyword_search', 'reranker', 'citation_generator'],
    },
    data_analyst: {
      enabled: true,
      tools: ['read_csv', 'read_excel', 'execute_sql', 'calculate_statistics', 'detect_anomalies', 'generate_charts'],
    },
    report: { enabled: true, tools: ['create_report', 'format_citations'] },
  },
}

export const PREVIEW_AGENTS = [
  {
    name: 'supervisor',
    title: 'Supervisor Agent',
    description: 'Understands requests, builds structured task plans, delegates work, and validates outputs.',
    phase: 'Phase 3',
    enabled: true,
    configured_tools: ['plan_task', 'delegate', 'validate'],
  },
  {
    name: 'research',
    title: 'Research Agent',
    description: 'Retrieves grounded company policy evidence via hybrid RAG with page-level citations.',
    phase: 'Phase 2',
    enabled: true,
    configured_tools: ['document_search', 'vector_retriever', 'keyword_search', 'reranker', 'citation_generator'],
  },
  {
    name: 'data_analyst',
    title: 'Data Analyst Agent',
    description: 'Performs deterministic calculations, trend analysis, and anomaly detection on structured data.',
    phase: 'Phase 3',
    enabled: true,
    configured_tools: ['read_csv', 'read_excel', 'execute_sql', 'calculate_statistics', 'detect_anomalies', 'generate_charts'],
  },
  {
    name: 'report',
    title: 'Report Generation Agent',
    description: 'Compiles research citations and analytical results into consistent, structured business reports.',
    phase: 'Phase 3',
    enabled: true,
    configured_tools: ['create_report', 'format_citations'],
  },
]

export const PREVIEW_MEMBERS = [
  {
    id: 'm1',
    user_id: 'u-super',
    email: 'ananya@nexora.com',
    full_name: 'Ananya Rao',
    role: 'super_admin',
    created_at: '2026-11-01T09:00:00Z',
  },
  {
    id: 'm2',
    user_id: 'u-admin',
    email: 'priya@nexora.com',
    full_name: 'Priya Sharma',
    role: 'admin',
    created_at: '2026-11-03T11:30:00Z',
  },
  {
    id: 'm3',
    user_id: 'u-member',
    email: 'rahul@nexora.com',
    full_name: 'Rahul Verma',
    role: 'member',
    created_at: '2026-11-05T14:15:00Z',
  },
]

export const PREVIEW_DOCUMENTS = [
  {
    id: 'doc-1',
    title: 'Expense Policy',
    filename: 'Expense_Policy.pdf',
    department: 'Finance',
    category: 'Policy',
    status: 'indexed',
    chunk_count: 18,
    file_size_bytes: 248320,
    created_at: '2026-11-10T08:20:00Z',
  },
  {
    id: 'doc-2',
    title: 'Employee Handbook',
    filename: 'Employee_Handbook.pdf',
    department: 'HR',
    category: 'Handbook',
    status: 'indexed',
    chunk_count: 64,
    file_size_bytes: 1204110,
    created_at: '2026-11-11T10:05:00Z',
  },
  {
    id: 'doc-3',
    title: 'Travel Reimbursement Policy',
    filename: 'Travel_Policy.pdf',
    department: 'Finance',
    category: 'Policy',
    status: 'pending',
    chunk_count: 0,
    file_size_bytes: 184320,
    created_at: '2026-11-15T12:40:00Z',
  },
  {
    id: 'doc-4',
    title: 'November Expenses Dataset',
    filename: 'November_Expenses.csv',
    department: 'Finance',
    category: 'Dataset',
    status: 'indexed',
    chunk_count: 4,
    file_size_bytes: 14820,
    created_at: '2026-11-30T16:00:00Z',
  },
]

export const PREVIEW_TASKS = [
  {
    id: 'task-1',
    user_query: 'Analyze November expenses against company travel policy and prepare a report.',
    status: 'completed',
    selected_agents: ['supervisor', 'research', 'data_analyst', 'report'],
    task_plan: [
      { step: 1, agent: 'supervisor', action: 'Create structured execution plan', status: 'completed' },
      { step: 2, agent: 'research', action: 'Retrieve local travel limit from Expense_Policy.pdf', status: 'completed' },
      { step: 3, agent: 'data_analyst', action: 'Calculate November total (₹27,200) and flag > ₹5,000', status: 'completed' },
      { step: 4, agent: 'report', action: 'Compile structured expense analysis report', status: 'completed' },
    ],
    created_at: '2026-12-01T09:15:00Z',
  },
  {
    id: 'task-2',
    user_query: 'Send November Expense Analysis Report to Finance department.',
    status: 'awaiting_approval',
    selected_agents: ['supervisor', 'report'],
    task_plan: [
      { step: 1, agent: 'supervisor', action: 'Validate report & detect sensitive external email action', status: 'completed' },
      { step: 2, agent: 'supervisor', action: 'Pause workflow for human approval', status: 'awaiting_approval' },
    ],
    created_at: '2026-12-01T10:02:00Z',
  },
]

export const PREVIEW_APPROVALS = [
  {
    id: 'appr-1',
    task_id: 'task-2',
    requested_by_agent: 'supervisor',
    action_type: 'send_email',
    description: 'Send November Expense Analysis Report to finance@nexora.com.',
    status: 'pending',
    created_at: '2026-12-01T10:02:00Z',
  },
]

export const PREVIEW_REPORTS = [
  {
    id: 'rep-1',
    title: 'November Expense Analysis Report',
    summary: 'Total November expenditure is ₹27,200. Two employees exceeded the ₹5,000 monthly local travel policy limit.',
    sections: [
      { heading: '1. Executive Summary', body: 'Reviewed 4 employee expense records against Expense_Policy.pdf (Page 3). Two claims exceed the ₹5,000 threshold and require review.' },
      { heading: '2. Total Company Expenses', body: '₹27,200 across Engineering (₹4,500), Marketing (₹7,200), HR (₹3,000), and Finance (₹12,500).' },
      { heading: '3. Policy Compliance', body: 'Maximum local travel reimbursement is ₹5,000 per month. Priya (₹7,200) and Sneha (₹12,500) exceeded this cap.' },
      { heading: '4. Recommendations', body: 'Request itemized receipts from Marketing and Finance before final reimbursement sign-off.' },
    ],
    citations: [
      { document: 'Expense_Policy.pdf', page: 3, section: 'Local Travel Reimbursement' },
      { document: 'November_Expenses.csv', page: null, section: 'Rows 1–4' },
    ],
    created_at: '2026-12-01T09:16:00Z',
  },
]

export const PREVIEW_AUDIT_LOGS = [
  {
    id: 'aud-1',
    actor_user_id: 'u-admin',
    action: 'document.uploaded',
    resource_type: 'document',
    resource_id: 'doc-3',
    details: { filename: 'Travel_Policy.pdf', department: 'Finance' },
    created_at: '2026-11-15T12:40:00Z',
  },
  {
    id: 'aud-2',
    actor_user_id: 'u-super',
    action: 'member.invited',
    resource_type: 'organization_member',
    resource_id: 'm2',
    details: { email: 'priya@nexora.com', role: 'admin' },
    created_at: '2026-11-03T11:30:00Z',
  },
  {
    id: 'aud-3',
    actor_user_id: 'u-super',
    action: 'org.created',
    resource_type: 'organization',
    resource_id: 'preview-nexora',
    details: { name: 'Nexora Technologies', slug: 'nexora' },
    created_at: '2026-11-01T09:00:00Z',
  },
]

export const ROLE_MATRIX = [
  { feature: 'Create organization', super_admin: 'Yes', admin: 'No', member: 'No' },
  { feature: 'Manage organization settings', super_admin: 'Yes', admin: 'Limited', member: 'No' },
  { feature: 'Invite / manage users', super_admin: 'Yes', admin: 'Members only', member: 'No' },
  { feature: 'Promote / remove admins', super_admin: 'Yes', admin: 'No', member: 'No' },
  { feature: 'Upload / update / delete documents', super_admin: 'Yes', admin: 'Yes', member: 'No' },
  { feature: 'Manage datasets', super_admin: 'Yes', admin: 'Yes', member: 'No' },
  { feature: 'Use AI workforce', super_admin: 'Yes', admin: 'Yes', member: 'Yes' },
  { feature: 'View permitted reports', super_admin: 'Yes', admin: 'Yes', member: 'Yes' },
  { feature: 'Manage agent configuration', super_admin: 'Yes', admin: 'Yes', member: 'No' },
  { feature: 'View audit logs', super_admin: 'Yes', admin: 'Yes', member: 'No' },
]

const PREVIEW_EXPENSES = [
  { employee: 'Rahul', department: 'Engineering', expense: 4500 },
  { employee: 'Priya', department: 'Marketing', expense: 7200 },
  { employee: 'Amit', department: 'HR', expense: 3000 },
  { employee: 'Sneha', department: 'Finance', expense: 12500 },
]

const PREVIEW_POLICY_FACTS = [
  {
    keywords: /local\s+travel|travel\s+(?:limit|reimbursement|cap|claim)|expense\s+(?:limit|policy|reimbursement)|claim\s+for\s+local/,
    text: '**Maximum local travel reimbursement limit:** **₹5,000** per month per employee.',
    citation: { document: 'Expense_Policy.pdf', page: 3, section: 'Local Travel Reimbursement' },
  },
  {
    keywords: /receipt|submit\s+expense|business\s+days/,
    text: '**Expense receipt deadline:** Submit itemized receipts within **7 business days** via the Finance portal.',
    citation: { document: 'Expense_Policy.pdf', page: 3, section: 'Submission Rules' },
  },
  {
    keywords: /flight|airfare|domestic\s+travel|meal\s+allowance|per\s+diem/,
    text: '**Domestic business travel:** Flight bookings require manager approval at least **5 days** before departure, and the daily meal allowance is **₹1,500** per day.',
    citation: { document: 'Travel_Policy.pdf', page: 5, section: 'Intercity Business Travel' },
  },
  {
    keywords: /annual\s+leave|paid\s+leave|vacation|leave\s+policy|pto/,
    text: '**Annual leave policy:** Full-time employees receive **20 days** of paid annual leave per calendar year.',
    citation: { document: 'Employee_Handbook.pdf', page: 8, section: 'Leave Policy' },
  },
  {
    keywords: /sick\s+leave|medical\s+leave/,
    text: '**Sick leave policy:** Full-time employees receive **10 days** of paid sick leave per calendar year.',
    citation: { document: 'Employee_Handbook.pdf', page: 8, section: 'Leave Policy' },
  },
  {
    keywords: /working\s+hours|office\s+hours|shift|timing/,
    text: '**Standard working hours:** **9:30 AM to 6:30 PM**, Monday through Friday.',
    citation: { document: 'Employee_Handbook.pdf', page: 8, section: 'Working Hours' },
  },
  {
    keywords: /remote|work\s+from\s+home|wfh|hybrid|stipend|home\s+office/,
    text: '**Hybrid remote work:** Up to **2 days per week** with team lead approval, plus a one-time home office equipment stipend of **₹15,000**.',
    citation: { document: 'Employee_Handbook.pdf', page: 12, section: 'Remote Work' },
  },
  {
    keywords: /password|mfa|security|phishing|2fa|authentication/,
    text: '**IT Security policy:** **MFA** is mandatory for all accounts. Passwords must be at least **12 characters** long and rotated every **90 days**. Report phishing to `security@nexora.com`.',
    citation: { document: 'IT_Security_Policy.pdf', page: 2, section: 'Password & MFA' },
  },
]

const GREETING_RE = /^\s*(?:h+i+|h+e+l+o+|h+e+y+|good\s+(?:morning|afternoon|evening)|greetings|namaste|yo)[!.,\s]*$/i
const THANKS_RE = /^\s*(?:thanks|thank\s+you|thank\s+you\s+so\s+much|thx|great\s+thanks|appreciate\s+it)[!.,\s]*$/i
const HELP_RE = /^\s*(?:help|who\s+are\s+you|what\s+can\s+you\s+do|how\s+can\s+you\s+help)[?!.,\s]*$/i

function detectPreviewSensitiveAction(query) {
  const q = query.toLowerCase()
  if (/send\s+email|email\s+the|send\s+(?:the\s+)?report|send\s+to\s+finance|company-wide\s+email/.test(q)) {
    return 'send_email'
  }
  if (/modify\s+employee|delete\s+employee/.test(q)) {
    return 'modify_employee_record'
  }
  if (/issue\s+(?:a\s+)?refund/.test(q)) {
    return 'issue_refund'
  }
  return null
}

function extractPreviewEmail(query) {
  const m = query.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
  return m ? m[0].toLowerCase() : null
}

function extractPreviewThreshold(query) {
  const m = query.match(/(?:₹|rs\.?|inr|above|over|exceed(?:ing|s)?|limit(?:\s+of)?|more\s+than)\s*([0-9][0-9,]*(?:\.[0-9]+)?)/i)
  if (!m) return 5000
  const n = Number(m[1].replace(/,/g, ''))
  return Number.isFinite(n) && n > 0 ? n : 5000
}

export function buildPreviewTaskPlan(query) {
  const q = query.toLowerCase()
  if (GREETING_RE.test(q) || THANKS_RE.test(q) || HELP_RE.test(q)) {
    return {
      agents: ['supervisor'],
      plan: [
        { step: 1, agent: 'supervisor', action: 'Respond formally to greeting or general inquiry', status: 'completed' },
      ],
      sensitiveAction: null,
    }
  }

  const research = /policy|handbook|leave|travel|hr|rule|doc|guideline|limit|security|mfa|password|stipend|remote|receipt|flight|meal|allow/.test(q)
  const analyst = /expense|spend|total|sales|csv|excel|budget|analyz|trend|anomal|unusual|calculate|average|dataset/.test(q) &&
    !(/leave\s+policy/.test(q) && !/expense|spend/.test(q))
  const report = /report|summary|summarize|prepare|export/.test(q) || (research && analyst)
  const sensitiveAction = detectPreviewSensitiveAction(q)

  const agents = ['supervisor']
  const plan = [
    { step: 1, agent: 'supervisor', action: 'Understand request and create structured execution plan', status: 'completed' },
  ]
  let step = 2
  if (research || !analyst) {
    agents.push('research')
    plan.push({ step: step++, agent: 'research', action: 'Retrieve tenant-isolated policy evidence with citations', status: 'completed' })
  }
  if (analyst) {
    agents.push('data_analyst')
    plan.push({ step: step++, agent: 'data_analyst', action: 'Run deterministic calculations and outlier detection', status: 'completed' })
  }
  if (report) {
    agents.push('report')
    plan.push({ step: step++, agent: 'report', action: 'Compile structured business report with sources', status: 'completed' })
  }
  plan.push({
    step,
    agent: 'supervisor',
    action: sensitiveAction
      ? `Pause for human approval before executing '${sensitiveAction}'`
      : 'Validate findings and deliver final response',
    status: sensitiveAction ? 'awaiting_approval' : 'completed',
  })

  return { agents, plan, sensitiveAction }
}

export function simulatePreviewWorkflow(query) {
  const trimmed = query.trim()

  if (GREETING_RE.test(trimmed)) {
    return {
      agents: ['supervisor'],
      plan: [{ step: 1, agent: 'supervisor', action: 'Respond formally to greeting', status: 'completed' }],
      content:
        'Hello! Welcome to AgentOS (Nexora Technologies Demo). I am your Supervisor Agent, coordinating specialized Research, Data Analyst, and Report agents.\n\nHow can I help you today? You can ask about **travel or leave policies**, analyze **November expenses**, or request a **structured report**.',
      citations: [],
      status: 'completed',
      report: null,
      approval: null,
    }
  }

  if (THANKS_RE.test(trimmed)) {
    return {
      agents: ['supervisor'],
      plan: [{ step: 1, agent: 'supervisor', action: 'Respond politely', status: 'completed' }],
      content: "You're welcome! Please let me know if there is anything else I can help you with today.",
      citations: [],
      status: 'completed',
      report: null,
      approval: null,
    }
  }

  if (HELP_RE.test(trimmed)) {
    return {
      agents: ['supervisor'],
      plan: [{ step: 1, agent: 'supervisor', action: 'Summarize platform capabilities', status: 'completed' }],
      content:
        'I am the **AgentOS Supervisor Agent**. In this Nexora demo you can try:\n' +
        '- **Policy Research:** *"What is the maximum local travel reimbursement limit and annual leave policy?"*\n' +
        '- **Expense Analysis & Reports:** *"Analyze November expenses against our travel policy and prepare a report."*\n' +
        '- **Human Approval:** *"Prepare an expense report and send email to finance@nexora.com."*\n' +
        '- **Grounded Refusal:** *"What is the CEO\'s private yacht allowance?"*\n\n' +
        'How can I help you today?',
      citations: [],
      status: 'completed',
      report: null,
      approval: null,
    }
  }

  const { agents, plan, sensitiveAction } = buildPreviewTaskPlan(trimmed)
  const q = trimmed.toLowerCase()
  const matchedFacts = PREVIEW_POLICY_FACTS.filter((f) => f.keywords.test(q))
  const citations = []
  const seenDocs = new Set()
  const addCitation = (c) => {
    const key = `${c.document}:${c.page ?? ''}`
    if (!seenDocs.has(key)) {
      seenDocs.add(key)
      citations.push(c)
    }
  }

  matchedFacts.forEach((f) => addCitation(f.citation))

  let analysisSummary = null
  let generatedReport = null
  const wantsAnalysis = agents.includes('data_analyst')

  if (wantsAnalysis) {
    const threshold = extractPreviewThreshold(trimmed)
    const total = PREVIEW_EXPENSES.reduce((sum, r) => sum + r.expense, 0)
    const avg = total / PREVIEW_EXPENSES.length
    const flagged = PREVIEW_EXPENSES.filter((r) => r.expense > threshold).sort((a, b) => b.expense - a.expense)
    const deptBreakdown = PREVIEW_EXPENSES.map((r) => `${r.department}: ₹${r.expense.toLocaleString()}`).join(', ')
    const flaggedList = flagged.length
      ? flagged.map((r) => `${r.employee} (₹${r.expense.toLocaleString()}, ${r.department})`).join(', ')
      : 'None'

    addCitation({ document: 'November_Expenses.csv', page: null, section: 'Rows 1–4' })

    analysisSummary =
      `- **Total November expenses:** **₹${total.toLocaleString()}** across ${PREVIEW_EXPENSES.length} records (Average: **₹${avg.toLocaleString()}**).\n` +
      `- **Department breakdown:** ${deptBreakdown}.\n` +
      `- **Flagged above ₹${threshold.toLocaleString()}:** **${flagged.length}** record(s) — ${flaggedList}.`

    if (agents.includes('report')) {
      const sections = [
        {
          heading: '1. Executive Summary',
          body: `Total November expenditure is ₹${total.toLocaleString()} across ${PREVIEW_EXPENSES.length} employee records, with ${flagged.length} item(s) exceeding ₹${threshold.toLocaleString()}.`,
        },
        {
          heading: '2. Total Company Expenses',
          body: `Total: ₹${total.toLocaleString()} | Average: ₹${avg.toLocaleString()} | Min: ₹3,000 | Max: ₹12,500.`,
        },
        {
          heading: '3. Department-wise Expenses',
          body: `${deptBreakdown}. Highest spend group: Finance (₹12,500).`,
        },
        {
          heading: '4. Unusual Spending & Outliers',
          body: flagged.length
            ? `Flagged ${flagged.length} record(s) exceeding ₹${threshold.toLocaleString()}: ${flaggedList}.`
            : `No records exceeded ₹${threshold.toLocaleString()}.`,
        },
      ]
      if (matchedFacts.length > 0) {
        sections.push({
          heading: `${sections.length + 1}. Policy Compliance`,
          body: matchedFacts.map((f) => f.text).join(' '),
        })
      }
      sections.push({
        heading: `${sections.length + 1}. Recommendations`,
        body: flagged.length
          ? 'Review flagged records with department leads and attach itemized receipts before sign-off.'
          : 'No policy breaches detected; archive report for audit records.',
      })

      generatedReport = {
        id: `rep-${Date.now()}`,
        title: `November Expense Analysis Report (Threshold ₹${threshold.toLocaleString()})`,
        summary: sections[0].body,
        sections,
        citations: [...citations],
        created_at: new Date().toISOString(),
      }
    }
  }

  let content = ''
  if (analysisSummary) {
    content = `${analysisSummary}`
    if (matchedFacts.length > 0) {
      content += `\n\n${matchedFacts.map((f) => `- ${f.text}`).join('\n')}`
    }
    if (generatedReport) {
      content += `\n\nA structured report (**${generatedReport.title}**) has been added to the **Reports** tab.`
    }
  } else if (matchedFacts.length > 0) {
    content = matchedFacts.map((f) => `- ${f.text}`).join('\n')
  } else {
    content = "I couldn't find sufficient information in the available company documents."
  }

  let approval = null
  if (sensitiveAction) {
    const email = sensitiveAction === 'send_email' ? extractPreviewEmail(trimmed) : null
    approval = {
      id: `appr-${Date.now()}`,
      requested_by_agent: 'supervisor',
      action_type: sensitiveAction,
      description: `Approve sensitive action '${sensitiveAction}' requested by: ${trimmed.slice(0, 140)}`,
      payload: {
        report_id: generatedReport?.id || null,
        recipient_email: email,
      },
      status: 'pending',
      created_at: new Date().toISOString(),
    }
    content += `\n\nWorkflow paused: **human approval is required** before executing \`${sensitiveAction}\`. Open the **Dashboard** to review and approve.`
  }

  return {
    agents,
    plan,
    content,
    citations,
    status: sensitiveAction ? 'awaiting_approval' : 'completed',
    report: generatedReport,
    approval,
  }
}

