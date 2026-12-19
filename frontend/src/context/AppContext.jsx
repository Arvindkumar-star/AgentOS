import { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../lib/api'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import {
  PREVIEW_AGENTS,
  PREVIEW_APPROVALS,
  PREVIEW_AUDIT_LOGS,
  PREVIEW_DOCUMENTS,
  PREVIEW_MEMBERS,
  PREVIEW_ORG,
  PREVIEW_REPORTS,
  PREVIEW_TASKS,
  simulatePreviewWorkflow,
} from '../data/previewData'

const AppContext = createContext(null)

const WELCOME_MESSAGE = {
  id: 'welcome-1',
  sender_type: 'agent',
  agent_name: 'supervisor',
  content:
    'Welcome to AgentOS. Ask a business question — for example: "Analyze November expenses against our travel policy and prepare a report."',
  metadata: {
    selected_agents: ['supervisor'],
    task_plan: [],
  },
  created_at: new Date().toISOString(),
}

export function AppProvider({ children }) {
  const [mode, setMode] = useState(isSupabaseConfigured ? 'auth' : 'preview')
  const [backendHealth, setBackendHealth] = useState(null)
  const [session, setSession] = useState(null)
  const [user, setUser] = useState(null)
  const [memberships, setMemberships] = useState([])
  const [activeOrgId, setActiveOrgId] = useState(isSupabaseConfigured ? '' : PREVIEW_ORG.id)
  const [previewRole, setPreviewRole] = useState('super_admin')
  const [authError, setAuthError] = useState('')
  const [loadingOrg, setLoadingOrg] = useState(false)

  // Workspace data — NEVER pre-populate demo data when Supabase is configured
  const [org, setOrg] = useState(isSupabaseConfigured ? null : PREVIEW_ORG)
  const [agents, setAgents] = useState(isSupabaseConfigured ? [] : PREVIEW_AGENTS)
  const [members, setMembers] = useState(isSupabaseConfigured ? [] : PREVIEW_MEMBERS)
  const [documents, setDocuments] = useState(isSupabaseConfigured ? [] : PREVIEW_DOCUMENTS)
  const [tasks, setTasks] = useState(isSupabaseConfigured ? [] : PREVIEW_TASKS)
  const [approvals, setApprovals] = useState(isSupabaseConfigured ? [] : PREVIEW_APPROVALS)
  const [reports, setReports] = useState(isSupabaseConfigured ? [] : PREVIEW_REPORTS)
  const [auditLogs, setAuditLogs] = useState(isSupabaseConfigured ? [] : PREVIEW_AUDIT_LOGS)
  const [messages, setMessages] = useState([WELCOME_MESSAGE])
  const [chatProcessing, setChatProcessing] = useState(false)

  const resetLiveData = () => {
    setOrg(null)
    setAgents([])
    setMembers([])
    setDocuments([])
    setTasks([])
    setApprovals([])
    setReports([])
    setAuditLogs([])
    setMessages([WELCOME_MESSAGE])
  }

  const token = session?.access_token || ''
  const isPreview = mode === 'preview'
  const activeRole = isPreview
    ? previewRole
    : memberships.find((m) => m.organization_id === activeOrgId)?.role || 'member'

  const canManageAdmin = activeRole === 'super_admin' || activeRole === 'admin'
  const isSuperAdmin = activeRole === 'super_admin'

  // Check backend health once on mount
  useEffect(() => {
    api
      .health()
      .then((h) => setBackendHealth(h))
      .catch(() => setBackendHealth(null))
  }, [])

  // Subscribe to Supabase Auth when configured
  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) return

    supabase.auth.getSession().then(({ data }) => {
      if (data.session) {
        setSession(data.session)
        setMode('live')
      }
    })

    const { data: listener } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession)
      if (nextSession) {
        setAuthError('')
        setMode('live')
      } else {
        setUser(null)
        setMemberships([])
        setActiveOrgId('')
        resetLiveData()
        setMode('auth')
      }
    })

    return () => listener.subscription.unsubscribe()
  }, [])

  // Load live user profile & org data when signed in
  useEffect(() => {
    if (mode !== 'live' || !token) return
    api
      .me(token)
      .then((me) => {
        setUser(me.user)
        setMemberships(me.memberships)
        if (me.memberships.length > 0) {
          setActiveOrgId(me.memberships[0].organization_id)
        }
      })
      .catch((err) => setAuthError(err.message))
  }, [mode, token])

  useEffect(() => {
    if (mode !== 'live' || !token || !activeOrgId || activeOrgId === PREVIEW_ORG.id) return
    let cancelled = false
    const loadAll = async () => {
      setLoadingOrg(true)
      setAuthError('')
      // Clear previous org state immediately so stale/demo rows never display.
      resetLiveData()
      try {
        const [orgData, agentList, memList, docList, taskList, apprList, repList] = await Promise.all([
          api.getOrg(token, activeOrgId),
          api.listAgents(token, activeOrgId),
          api.listMembers(token, activeOrgId),
          api.listDocuments(token, activeOrgId),
          api.listTasks(token, activeOrgId),
          api.listApprovals(token, activeOrgId),
          api.listReports(token, activeOrgId),
        ])
        if (cancelled) return
        setOrg(orgData)
        setAgents(agentList)
        setMembers(memList)
        setDocuments(docList)
        setTasks(taskList)
        setApprovals(apprList)
        setReports(repList)
        if (canManageAdmin) {
          const logs = await api.listAuditLogs(token, activeOrgId).catch(() => [])
          if (!cancelled) setAuditLogs(logs)
        }
      } catch (err) {
        if (!cancelled) setAuthError(`Failed to load organization data: ${err.message}`)
      } finally {
        if (!cancelled) setLoadingOrg(false)
      }
    }
    loadAll()
    return () => {
      cancelled = true
    }
  }, [mode, token, activeOrgId, canManageAdmin])

  const enterPreviewMode = () => {
    setMode('preview')
    setOrg(PREVIEW_ORG)
    setAgents(PREVIEW_AGENTS)
    setMembers(PREVIEW_MEMBERS)
    setDocuments(PREVIEW_DOCUMENTS)
    setTasks(PREVIEW_TASKS)
    setApprovals(PREVIEW_APPROVALS)
    setReports(PREVIEW_REPORTS)
    setAuditLogs(PREVIEW_AUDIT_LOGS)
  }

  const signOut = async () => {
    if (supabase) await supabase.auth.signOut()
    setSession(null)
    setUser(null)
    setMemberships([])
    setActiveOrgId('')
    setAuthError('')
    resetLiveData()
    setMode(isSupabaseConfigured ? 'auth' : 'preview')
  }

  const pushAudit = (action, resourceType, resourceId, details = {}) => {
    setAuditLogs((prev) => [
      {
        id: `aud-${Date.now()}`,
        actor_user_id: user?.id || `preview-${previewRole}`,
        action,
        resource_type: resourceType,
        resource_id: resourceId,
        details,
        created_at: new Date().toISOString(),
      },
      ...prev,
    ])
  }

  const createOrganization = async ({ name, slug }) => {
    if (!isPreview && token) {
      const created = await api.createOrg(token, { name, slug })
      const me = await api.me(token)
      setUser(me.user)
      setMemberships(me.memberships)
      setActiveOrgId(created.id)
      setOrg(created)
      return created
    }
    const created = {
      ...PREVIEW_ORG,
      id: `preview-${slug}-${Date.now()}`,
      name,
      slug,
    }
    setOrg(created)
    setActiveOrgId(created.id)
    setPreviewRole('super_admin')
    pushAudit('org.created', 'organization', created.id, { name, slug })
    return created
  }

  const addDocument = async ({ title, filename, department, category, file }) => {
    if (!canManageAdmin) throw new Error('Only admins can upload company documents.')
    if (!isPreview && token) {
      if (!file) {
        throw new Error('Please choose a file (.pdf, .docx, .txt, or .csv) to upload.')
      }
      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', title)
      fd.append('department', department)
      fd.append('category', category)
      const created = await api.uploadDocument(token, activeOrgId, fd)
      setDocuments((prev) => [created, ...prev])
      return created
    }
    const created = {
      id: `doc-${Date.now()}`,
      title,
      filename,
      department,
      category,
      status: 'pending',
      chunk_count: 0,
      file_size_bytes: file?.size || 0,
      created_at: new Date().toISOString(),
    }
    setDocuments((prev) => [created, ...prev])
    pushAudit('document.uploaded', 'document', created.id, { filename, department })
    return created
  }

  const deleteDocument = async (docId) => {
    if (!canManageAdmin) throw new Error('Only admins can delete company documents.')
    const doc = documents.find((d) => d.id === docId)
    if (!isPreview && token) {
      await api.deleteDocument(token, activeOrgId, docId)
    }
    setDocuments((prev) => prev.filter((d) => d.id !== docId))
    pushAudit('document.deleted', 'document', docId, { filename: doc?.filename || '' })
  }

  const inviteMember = async ({ email, fullName, role }) => {
    if (!canManageAdmin) throw new Error('Only admins can invite users.')
    if (activeRole === 'admin' && role !== 'member') {
      throw new Error('Only a super_admin can invite admin or super_admin users.')
    }
    if (!isPreview && token) {
      const created = await api.inviteMember(token, activeOrgId, {
        email,
        full_name: fullName,
        role,
      })
      setMembers((prev) => [...prev, created])
      const logs = await api.listAuditLogs(token, activeOrgId).catch(() => auditLogs)
      setAuditLogs(logs)
      return created
    }
    const created = {
      id: `m-${Date.now()}`,
      user_id: `u-${Date.now()}`,
      email,
      full_name: fullName || email.split('@')[0],
      role,
      created_at: new Date().toISOString(),
    }
    setMembers((prev) => [...prev, created])
    pushAudit('member.invited', 'organization_member', created.id, { email, role })
    return created
  }

  const updateMemberRole = async (targetUserId, nextRole) => {
    if (!isSuperAdmin) throw new Error('Only a super_admin can change member roles.')
    if (!isPreview && token) {
      const updated = await api.updateMemberRole(token, activeOrgId, targetUserId, nextRole)
      setMembers((prev) => prev.map((m) => (m.user_id === targetUserId ? updated : m)))
      const logs = await api.listAuditLogs(token, activeOrgId).catch(() => auditLogs)
      setAuditLogs(logs)
      return updated
    }
    setMembers((prev) =>
      prev.map((m) => (m.user_id === targetUserId ? { ...m, role: nextRole } : m)),
    )
    pushAudit('member.role_changed', 'organization_member', targetUserId, { new_role: nextRole })
  }

  const removeMember = async (targetUserId) => {
    if (!canManageAdmin) throw new Error('Only admins can remove team members.')
    if (!isPreview && token) {
      await api.removeMember(token, activeOrgId, targetUserId)
      setMembers((prev) => prev.filter((m) => m.user_id !== targetUserId))
      const logs = await api.listAuditLogs(token, activeOrgId).catch(() => auditLogs)
      setAuditLogs(logs)
      return
    }
    setMembers((prev) => prev.filter((m) => m.user_id !== targetUserId))
    pushAudit('member.removed', 'organization_member', targetUserId)
  }

  const decideApproval = async (approvalId, decision, recipientEmail = '') => {
    if (!canManageAdmin) throw new Error('Only admins can decide approval requests.')
    if (!isPreview && token) {
      const updated = await api.decideApproval(
        token,
        activeOrgId,
        approvalId,
        decision,
        '',
        recipientEmail || null,
      )
      setApprovals((prev) => prev.map((a) => (a.id === approvalId ? updated : a)))
      // Refresh tasks so Dashboard & Agent Activity immediately reflect completed/cancelled status.
      const updatedTasks = await api.listTasks(token, activeOrgId)
      setTasks(updatedTasks)
      return updated
    }
    const target = approvals.find((a) => a.id === approvalId)
    const nextTaskStatus = decision === 'approved' ? 'completed' : 'cancelled'
    setApprovals((prev) =>
      prev.map((a) =>
        a.id === approvalId
          ? {
              ...a,
              status: decision,
              decided_at: new Date().toISOString(),
              payload: {
                ...(a.payload || {}),
                recipient_email: recipientEmail || a.payload?.recipient_email || null,
                email_delivery:
                  decision === 'approved' && a.action_type === 'send_email'
                    ? {
                        status: 'preview_simulated',
                        recipient: recipientEmail || null,
                        message: 'Preview mode — connect Gmail SMTP in backend/.env to send real emails.',
                      }
                    : undefined,
              },
            }
          : a,
      ),
    )
    if (target?.task_id) {
      setTasks((prev) =>
        prev.map((t) => (t.id === target.task_id ? { ...t, status: nextTaskStatus } : t)),
      )
    }
    pushAudit(`approval.${decision}`, 'approval', approvalId, { recipient: recipientEmail || null })
    return {
      payload: {
        email_delivery: {
          status: 'preview_simulated',
          message: 'Preview mode — connect Gmail SMTP in backend/.env to send real emails.',
        },
      },
    }
  }

  const toggleAgent = async (agentName) => {
    if (!canManageAdmin) throw new Error('Only admins can modify agent configuration.')
    const nextConfig = {
      ...(org.agent_config || {}),
      [agentName]: {
        ...(org.agent_config?.[agentName] || {}),
        enabled: !(org.agent_config?.[agentName]?.enabled ?? true),
      },
    }
    if (!isPreview && token) {
      const updated = await api.updateAgentConfig(token, activeOrgId, nextConfig)
      setOrg(updated)
    } else {
      setOrg((prev) => ({ ...prev, agent_config: nextConfig }))
    }
    setAgents((prev) =>
      prev.map((a) => (a.name === agentName ? { ...a, enabled: nextConfig[agentName].enabled } : a)),
    )
    pushAudit('agent_config.updated', 'organization', org.id, { agent: agentName })
  }

  const sendChatMessage = async (content) => {
    if (!isPreview && token && activeOrgId) {
      const tempId = `temp-u-${Date.now()}`
      // Optimistically show the user's question right away while agents process.
      setMessages((prev) => [
        ...prev,
        {
          id: tempId,
          sender_type: 'user',
          agent_name: null,
          content,
          metadata: {},
          created_at: new Date().toISOString(),
        },
      ])
      setChatProcessing(true)
      try {
        const conv = await api.createConversation(token, activeOrgId, content.slice(0, 60))
        const createdMsgs = await api.sendMessage(token, activeOrgId, conv.id, content)
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== tempId),
          ...createdMsgs,
        ])
        const [updatedTasks, updatedReports, updatedApprovals] = await Promise.all([
          api.listTasks(token, activeOrgId),
          api.listReports(token, activeOrgId),
          api.listApprovals(token, activeOrgId),
        ])
        setTasks(updatedTasks)
        setReports(updatedReports)
        setApprovals(updatedApprovals)
      } catch (err) {
        setMessages((prev) => [
          ...prev,
          {
            id: `err-${Date.now()}`,
            sender_type: 'agent',
            agent_name: 'supervisor',
            content: `Error processing request: ${err.message}`,
            metadata: {},
            created_at: new Date().toISOString(),
          },
        ])
      } finally {
        setChatProcessing(false)
      }
      return
    }
    const userMsg = {
      id: `msg-u-${Date.now()}`,
      sender_type: 'user',
      agent_name: null,
      content,
      metadata: {},
      created_at: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, userMsg])
    setChatProcessing(true)

    await new Promise((resolve) => setTimeout(resolve, 450))

    const result = simulatePreviewWorkflow(content)
    const taskId = `task-${Date.now()}`
    const agentMsg = {
      id: `msg-a-${Date.now() + 1}`,
      sender_type: 'agent',
      agent_name: 'supervisor',
      content: result.content,
      metadata: {
        task_id: taskId,
        selected_agents: result.agents,
        task_plan: result.plan,
        citations: result.citations,
        report_id: result.report?.id || null,
        approval_id: result.approval?.id || null,
      },
      created_at: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, agentMsg])
    setTasks((prev) => [
      {
        id: taskId,
        user_query: content,
        status: result.status,
        selected_agents: result.agents,
        task_plan: result.plan,
        created_at: new Date().toISOString(),
      },
      ...prev,
    ])
    if (result.report) {
      setReports((prev) => [result.report, ...prev])
    }
    if (result.approval) {
      setApprovals((prev) => [{ ...result.approval, task_id: taskId }, ...prev])
    }
    setChatProcessing(false)
  }

  return (
    <AppContext.Provider
      value={{
        mode,
        token,
        isPreview,
        isSupabaseConfigured,
        backendHealth,
        user,
        authError,
        setAuthError,
        loadingOrg,
        memberships,
        activeOrgId,
        setActiveOrgId,
        activeRole,
        previewRole,
        setPreviewRole,
        canManageAdmin,
        isSuperAdmin,
        org,
        agents,
        members,
        documents,
        tasks,
        approvals,
        reports,
        auditLogs,
        messages,
        chatProcessing,
        enterPreviewMode,
        signOut,
        createOrganization,
        addDocument,
        deleteDocument,
        inviteMember,
        updateMemberRole,
        removeMember,
        decideApproval,
        toggleAgent,
        sendChatMessage,
      }}
    >
      {children}
    </AppContext.Provider>
  )
}

export function useApp() {
  return useContext(AppContext)
}
