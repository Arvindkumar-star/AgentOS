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

export function buildPreviewTaskPlan(query) {
  const q = query.toLowerCase()
  const agents = ['supervisor']
  const plan = [
    { step: 1, agent: 'supervisor', action: 'Parse user request and create structured plan', status: 'completed' },
  ]
  const research = /policy|handbook|leave|travel|hr|rule|doc|guideline/.test(q)
  const analyst = /expense|spend|total|sales|csv|excel|budget|analyz|trend|anomal/.test(q)
  const report = /report|summary|summarize|prepare|export/.test(q)

  let step = 2
  if (research || !analyst) {
    agents.push('research')
    plan.push({ step: step++, agent: 'research', action: 'Retrieve tenant-isolated documents with citations', status: 'pending' })
  }
  if (analyst) {
    agents.push('data_analyst')
    plan.push({ step: step++, agent: 'data_analyst', action: 'Execute deterministic Python/SQL calculations', status: 'pending' })
  }
  if (report || (research && analyst)) {
    agents.push('report')
    plan.push({ step: step++, agent: 'report', action: 'Compile structured business report', status: 'pending' })
  }
  plan.push({ step, agent: 'supervisor', action: 'Validate outputs and deliver final response', status: 'pending' })
  return { agents, plan }
}

