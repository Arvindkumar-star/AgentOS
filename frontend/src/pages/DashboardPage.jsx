import { useState } from 'react'
import { AlertTriangle, Bot, CheckCircle2, FileText, FolderKanban, Mail, Users } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { Badge, statusTone } from '../components/Badge'

export function DashboardPage({ onNavigate }) {
  const { org, agents, tasks, documents, reports, members, approvals, canManageAdmin, decideApproval } =
    useApp()
  const [recipientMap, setRecipientMap] = useState({})
  const [sendingId, setSendingId] = useState(null)
  const [notice, setNotice] = useState({ type: '', text: '' })

  const pendingApprovals = approvals.filter((a) => a.status === 'pending')
  const completedTasks = tasks.filter((t) => t.status === 'completed').length

  const stats = [
    { label: 'Core Agents', value: agents.filter((a) => a.enabled).length, icon: Bot },
    { label: 'Tasks Completed', value: completedTasks, icon: CheckCircle2 },
    { label: 'Documents Indexed', value: documents.filter((d) => d.status === 'indexed').length, icon: FolderKanban },
    { label: 'Team Members', value: members.length, icon: Users },
    { label: 'Generated Reports', value: reports.length, icon: FileText },
  ]

  const handleDecision = async (item, decision) => {
    setNotice({ type: '', text: '' })
    const recipient = (recipientMap[item.id] ?? item.payload?.recipient_email ?? '').trim()
    setSendingId(item.id)
    try {
      const updated = await decideApproval(item.id, decision, recipient)
      const delivery = updated?.payload?.email_delivery
      if (decision === 'rejected') {
        setNotice({ type: 'info', text: 'Action rejected and workflow marked cancelled.' })
      } else if (delivery?.status === 'sent') {
        setNotice({ type: 'success', text: delivery.message || `Email sent to ${delivery.recipient}.` })
      } else if (delivery?.status === 'not_configured') {
        setNotice({
          type: 'warn',
          text: 'Approved & logged, but email was NOT sent yet — add SMTP_USER and SMTP_PASSWORD in backend/.env.',
        })
      } else if (delivery?.status === 'failed') {
        setNotice({ type: 'error', text: delivery.error || 'Approved, but SMTP email delivery failed.' })
      } else if (delivery?.message) {
        setNotice({ type: 'info', text: delivery.message })
      } else {
        setNotice({ type: 'success', text: 'Approval recorded and workflow marked completed.' })
      }
    } catch (err) {
      setNotice({ type: 'error', text: err.message })
    } finally {
      setSendingId(null)
    }
  }

  return (
    <div className="space-y-6 max-w-6xl">
      <div className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900 to-slate-900/50 p-4 sm:p-6 flex items-center justify-between gap-4 flex-wrap">
        <div className="min-w-0">
          <p className="text-xs uppercase tracking-wider text-indigo-400 font-medium">
            Multi-Tenant Workspace
          </p>
          <h2 className="text-xl sm:text-2xl font-semibold mt-1 break-words">{org?.name || 'Workspace'}</h2>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Default currency: <span className="text-slate-200">{org?.settings?.default_currency || 'INR'}</span> · Slug:{' '}
            <code className="text-slate-300">{org?.slug || '—'}</code>
          </p>
        </div>
        <div className="flex flex-wrap gap-2 w-full sm:w-auto">
          <button
            onClick={() => onNavigate('chat')}
            className="flex-1 sm:flex-initial text-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 transition"
          >
            Open AI Workforce Chat
          </button>
          <button
            onClick={() => onNavigate('knowledge')}
            className="flex-1 sm:flex-initial text-center rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800 transition"
          >
            View Knowledge Base
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 sm:gap-4">
        {stats.map(({ label, value, icon: Icon }, idx) => (
          <div
            key={label}
            className={`rounded-xl border border-slate-800 bg-slate-900/60 p-4 ${
              idx === stats.length - 1 ? 'col-span-2 sm:col-span-1' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2 text-slate-400">
              <span className="text-xs font-medium">{label}</span>
              <Icon className="h-4 w-4 text-indigo-400 shrink-0" />
            </div>
            <p className="text-2xl font-semibold mt-2">{value}</p>
          </div>
        ))}
      </div>

      {notice.text && (
        <div
          className={`rounded-xl border px-4 py-3 text-xs ${
            notice.type === 'success'
              ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200'
              : notice.type === 'error'
                ? 'border-rose-500/40 bg-rose-500/10 text-rose-200'
                : 'border-amber-500/40 bg-amber-500/10 text-amber-200'
          }`}
        >
          {notice.text}
        </div>
      )}

      {pendingApprovals.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 sm:p-5 space-y-3">
          <div className="flex items-center gap-2 text-amber-300 font-medium text-sm">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>Pending Human-in-the-Loop Approvals ({pendingApprovals.length})</span>
          </div>
          {pendingApprovals.map((item) => {
            const isEmail = item.action_type === 'send_email'
            const emailVal = recipientMap[item.id] ?? item.payload?.recipient_email ?? ''
            return (
              <div
                key={item.id}
                className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3.5 rounded-lg border border-slate-800 bg-slate-950/60 p-3.5 sm:p-4"
              >
                <div className="w-full sm:flex-1 sm:min-w-0 space-y-2.5">
                  <div className="space-y-1">
                    <p className="text-sm font-medium text-slate-200 leading-snug break-words">
                      {item.description}
                    </p>
                    <p className="text-xs text-slate-400 leading-relaxed break-words">
                      Action: <code className="text-slate-300">{item.action_type}</code> · Requested by{' '}
                      <span className="text-slate-300">{item.requested_by_agent}</span>
                    </p>
                  </div>
                  {isEmail && canManageAdmin && (
                    <div className="flex items-center gap-2 w-full sm:max-w-sm">
                      <Mail className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                      <input
                        type="email"
                        value={emailVal}
                        onChange={(e) =>
                          setRecipientMap((prev) => ({ ...prev, [item.id]: e.target.value }))
                        }
                        placeholder="Recipient email (e.g. finance@company.com)"
                        className="w-full min-w-0 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                      />
                    </div>
                  )}
                </div>

                {canManageAdmin ? (
                  <div className="flex items-center gap-2 w-full sm:w-auto sm:shrink-0">
                    <button
                      disabled={sendingId === item.id}
                      onClick={() => handleDecision(item, 'approved')}
                      className="flex-1 sm:flex-initial rounded-md bg-emerald-600 px-3.5 py-2 sm:py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50 whitespace-nowrap text-center"
                    >
                      {sendingId === item.id
                        ? 'Processing...'
                        : isEmail
                          ? 'Approve & Send'
                          : 'Approve'}
                    </button>
                    <button
                      disabled={sendingId === item.id}
                      onClick={() => handleDecision(item, 'rejected')}
                      className="flex-1 sm:flex-initial rounded-md border border-rose-500/40 px-3.5 py-2 sm:py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/10 disabled:opacity-50 whitespace-nowrap text-center"
                    >
                      Reject
                    </button>
                  </div>
                ) : (
                  <Badge tone="slate">Admin approval required</Badge>
                )}
              </div>
            )
          })}
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-sm font-semibold">Recent Workflows</h3>
          <button onClick={() => onNavigate('activity')} className="text-xs text-indigo-400 hover:underline">
            View Agent Monitor →
          </button>
        </div>
        <div className="divide-y divide-slate-800/70">
          {tasks.length === 0 ? (
            <p className="px-5 py-6 text-sm text-slate-500">No workflows executed yet.</p>
          ) : (
            tasks.map((task) => (
              <div
                key={task.id}
                className="px-4 sm:px-5 py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-4"
              >
                <div className="min-w-0">
                  <p className="text-sm text-slate-200 truncate">{task.user_query}</p>
                  <p className="text-xs text-slate-500 mt-0.5 break-words">
                    Agents: {task.selected_agents.join(' → ')}
                  </p>
                </div>
                <div className="shrink-0">
                  <Badge tone={statusTone(task.status)}>{task.status}</Badge>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
