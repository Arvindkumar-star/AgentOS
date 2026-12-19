const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

async function request(path, { method = 'GET', token, body, isFormData = false } = {}) {
  const headers = {}
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }
  if (!isFormData && body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: isFormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (res.status === 204) {
    return null
  }

  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const error = new Error(data.detail || `Request failed (${res.status})`)
    error.status = res.status
    throw error
  }
  return data
}

export const api = {
  health: () => request('/health'),
  me: (token) => request('/auth/me', { token }),
  createOrg: (token, body) => request('/organizations', { method: 'POST', token, body }),
  getOrg: (token, orgId) => request(`/organizations/${orgId}`, { token }),
  updateOrg: (token, orgId, body) =>
    request(`/organizations/${orgId}`, { method: 'PATCH', token, body }),
  updateAgentConfig: (token, orgId, agentConfig) =>
    request(`/organizations/${orgId}/agent-config`, {
      method: 'PUT',
      token,
      body: { agent_config: agentConfig },
    }),

  listMembers: (token, orgId) => request(`/organizations/${orgId}/members`, { token }),
  inviteMember: (token, orgId, body) =>
    request(`/organizations/${orgId}/members`, { method: 'POST', token, body }),
  updateMemberRole: (token, orgId, userId, role) =>
    request(`/organizations/${orgId}/members/${userId}/role`, {
      method: 'PATCH',
      token,
      body: { role },
    }),
  removeMember: (token, orgId, userId) =>
    request(`/organizations/${orgId}/members/${userId}`, { method: 'DELETE', token }),

  listDocuments: (token, orgId, department) =>
    request(
      `/organizations/${orgId}/documents${department ? `?department=${encodeURIComponent(department)}` : ''}`,
      { token },
    ),
  uploadDocument: (token, orgId, formData) =>
    request(`/organizations/${orgId}/documents/upload`, {
      method: 'POST',
      token,
      body: formData,
      isFormData: true,
    }),
  deleteDocument: (token, orgId, docId) =>
    request(`/organizations/${orgId}/documents/${docId}`, { method: 'DELETE', token }),

  listAgents: (token, orgId) => request(`/organizations/${orgId}/agents`, { token }),
  listConversations: (token, orgId) =>
    request(`/organizations/${orgId}/conversations`, { token }),
  createConversation: (token, orgId, title) =>
    request(`/organizations/${orgId}/conversations`, {
      method: 'POST',
      token,
      body: { title },
    }),
  listMessages: (token, orgId, convId) =>
    request(`/organizations/${orgId}/conversations/${convId}/messages`, { token }),
  sendMessage: (token, orgId, convId, content) =>
    request(`/organizations/${orgId}/conversations/${convId}/messages`, {
      method: 'POST',
      token,
      body: { content },
    }),

  listTasks: (token, orgId) => request(`/organizations/${orgId}/tasks`, { token }),
  listApprovals: (token, orgId) => request(`/organizations/${orgId}/approvals`, { token }),
  decideApproval: (token, orgId, approvalId, decision, decisionNote = '', recipientEmail = null) =>
    request(`/organizations/${orgId}/approvals/${approvalId}/decide`, {
      method: 'POST',
      token,
      body: {
        decision,
        decision_note: decisionNote,
        recipient_email: recipientEmail || undefined,
      },
    }),
  listReports: (token, orgId) => request(`/organizations/${orgId}/reports`, { token }),
  listAuditLogs: (token, orgId) => request(`/organizations/${orgId}/audit-logs`, { token }),
  analyzeCsv: (token, orgId, body) =>
    request(`/organizations/${orgId}/analyze-csv`, { method: 'POST', token, body }),
}

