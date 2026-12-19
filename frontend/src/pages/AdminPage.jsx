import { useState } from 'react'
import { Lock, ShieldCheck, Trash2, UserPlus } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { ROLE_MATRIX } from '../data/previewData'
import { Badge, roleTone } from '../components/Badge'

const TABS = [
  { id: 'users', label: 'User Management' },
  { id: 'knowledge', label: 'Knowledge Management' },
  { id: 'agents', label: 'Agent Configuration' },
  { id: 'audit', label: 'Security & Audit' },
]

export function AdminPage() {
  const {
    user,
    activeRole,
    canManageAdmin,
    isSuperAdmin,
    members,
    documents,
    agents,
    auditLogs,
    inviteMember,
    updateMemberRole,
    removeMember,
    toggleAgent,
  } = useApp()

  const [tab, setTab] = useState('users')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [role, setRole] = useState('member')
  const [busyId, setBusyId] = useState(null)
  const [feedback, setFeedback] = useState({ type: '', text: '' })

  const handleInvite = async (e) => {
    e.preventDefault()
    setFeedback({ type: '', text: '' })
    if (!email.trim()) return
    try {
      await inviteMember({ email: email.trim(), fullName: fullName.trim(), role })
      setEmail('')
      setFullName('')
      setRole('member')
      setFeedback({
        type: 'success',
        text: 'Member invited, invite email triggered, and event recorded in audit logs.',
      })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    }
  }

  const handleRoleChange = async (member, nextRole) => {
    if (member.role === nextRole) return
    setFeedback({ type: '', text: '' })
    setBusyId(member.user_id)
    try {
      await updateMemberRole(member.user_id, nextRole)
      setFeedback({
        type: 'success',
        text: `Updated ${member.full_name}'s role from ${member.role} to ${nextRole}.`,
      })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setBusyId(null)
    }
  }

  const handleRemove = async (member) => {
    if (!window.confirm(`Remove ${member.full_name} (${member.email}) from this organization?`)) {
      return
    }
    setFeedback({ type: '', text: '' })
    setBusyId(member.user_id)
    try {
      await removeMember(member.user_id)
      setFeedback({
        type: 'success',
        text: `Removed ${member.full_name} from the organization.`,
      })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message })
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="space-y-6 max-w-6xl">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-indigo-400" />
          <h2 className="text-lg font-semibold">Admin Dashboard</h2>
          <Badge tone={roleTone(activeRole)}>{activeRole}</Badge>
        </div>
        <p className="text-xs text-slate-400">
          Security note: Hiding controls in React is never security — FastAPI + Supabase RLS independently enforce every rule.
        </p>
      </div>

      {!canManageAdmin && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 flex items-center gap-3 text-sm text-amber-200">
          <Lock className="h-4 w-4 shrink-0" />
          You are viewing as <strong>member</strong>. Write actions and audit logs are restricted to admins and super_admins (HTTP 403 on backend).
        </div>
      )}

      <div className="flex gap-2 flex-wrap border-b border-slate-800 pb-3">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
              tab === t.id
                ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30'
                : 'text-slate-400 hover:bg-slate-900 hover:text-slate-200'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'users' && (
        <div className="space-y-4">
          <form onSubmit={handleInvite} className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <input
              disabled={!canManageAdmin}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
              placeholder="colleague@company.com"
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm disabled:opacity-50"
            />
            <input
              disabled={!canManageAdmin}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full name"
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm disabled:opacity-50"
            />
            <select
              disabled={!canManageAdmin}
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm disabled:opacity-50"
            >
              <option value="member">member</option>
              {isSuperAdmin && <option value="admin">admin (super_admin only)</option>}
            </select>
            <button
              disabled={!canManageAdmin}
              type="submit"
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-40 flex items-center justify-center gap-2"
            >
              <UserPlus className="h-4 w-4" /> Invite
            </button>
          </form>

          {feedback.text && (
            <p
              className={`text-xs ${
                feedback.type === 'error' ? 'text-rose-400' : 'text-emerald-400'
              }`}
            >
              {feedback.text}
            </p>
          )}

          <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-800">
                <tr>
                  <th className="px-5 py-3">User</th>
                  <th className="px-5 py-3">Email</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {members.map((m) => {
                  const isSelf = user?.id && m.user_id === user.id
                  const canEditRole = isSuperAdmin && !isSelf
                  const canRemove =
                    !isSelf && (isSuperAdmin || (activeRole === 'admin' && m.role === 'member'))

                  return (
                    <tr key={m.id} className="hover:bg-slate-900/60">
                      <td className="px-5 py-3 font-medium text-slate-200">
                        {m.full_name}
                        {isSelf && (
                          <span className="ml-2 text-[11px] font-normal text-slate-500">(you)</span>
                        )}
                      </td>
                      <td className="px-5 py-3 text-slate-400">{m.email}</td>
                      <td className="px-5 py-3">
                        {canEditRole ? (
                          <select
                            disabled={busyId === m.user_id}
                            value={m.role}
                            onChange={(e) => handleRoleChange(m, e.target.value)}
                            className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 disabled:opacity-50"
                          >
                            <option value="member">member</option>
                            <option value="admin">admin</option>
                            <option value="super_admin">super_admin</option>
                          </select>
                        ) : (
                          <Badge tone={roleTone(m.role)}>{m.role}</Badge>
                        )}
                      </td>
                      <td className="px-5 py-3 text-right">
                        {canRemove ? (
                          <button
                            disabled={busyId === m.user_id}
                            onClick={() => handleRemove(m)}
                            className="inline-flex items-center gap-1 rounded-md border border-rose-500/30 px-2.5 py-1 text-xs text-rose-300 hover:bg-rose-500/10 disabled:opacity-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            Remove
                          </button>
                        ) : (
                          <span className="text-xs text-slate-600">—</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'knowledge' && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
          <p className="text-sm text-slate-300">
            Total tracked documents: <strong>{documents.length}</strong> · Indexed:{' '}
            <strong>{documents.filter((d) => d.status === 'indexed').length}</strong> · Pending:{' '}
            <strong>{documents.filter((d) => d.status === 'pending').length}</strong>
          </p>
          <p className="text-xs text-slate-400 mt-2">
            Use the <strong>Knowledge Base</strong> tab to upload or delete files. Deletion cleans up both Supabase Storage and <code>pgvector</code> chunks inside the tenant boundary.
          </p>
        </div>
      )}

      {tab === 'agents' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {agents.map((agent) => (
            <div key={agent.name} className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 flex items-center justify-between gap-4">
              <div>
                <p className="text-sm font-semibold text-slate-200">{agent.title}</p>
                <p className="text-xs text-slate-400 mt-0.5">
                  {(agent.configured_tools || []).length} permitted tools
                </p>
              </div>
              <button
                disabled={!canManageAdmin}
                onClick={() => toggleAgent(agent.name)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium border disabled:opacity-40 ${
                  agent.enabled
                    ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                    : 'bg-slate-800 border-slate-700 text-slate-400'
                }`}
              >
                {agent.enabled ? 'Enabled' : 'Disabled'}
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === 'audit' && (
        <div className="space-y-6">
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-x-auto">
            <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold">
              Audit Logs
            </div>
            {canManageAdmin ? (
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase text-slate-500 border-b border-slate-800">
                  <tr>
                    <th className="px-5 py-2.5">Action</th>
                    <th className="px-5 py-2.5">Resource</th>
                    <th className="px-5 py-2.5">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {auditLogs.map((log) => (
                    <tr key={log.id}>
                      <td className="px-5 py-2.5 font-mono text-xs text-indigo-300">{log.action}</td>
                      <td className="px-5 py-2.5 text-xs text-slate-300">{log.resource_type}</td>
                      <td className="px-5 py-2.5 text-xs text-slate-400 max-w-xs break-all">{JSON.stringify(log.details)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="p-5 text-sm text-slate-500">Audit logs require admin or super_admin role.</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-x-auto">
            <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold">
              RBAC Permission Matrix
            </div>
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-800">
                <tr>
                  <th className="px-5 py-2.5">Feature</th>
                  <th className="px-5 py-2.5">super_admin</th>
                  <th className="px-5 py-2.5">admin</th>
                  <th className="px-5 py-2.5">member</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {ROLE_MATRIX.map((row) => (
                  <tr key={row.feature}>
                    <td className="px-5 py-2 text-slate-200">{row.feature}</td>
                    <td className="px-5 py-2 text-indigo-300">{row.super_admin}</td>
                    <td className="px-5 py-2 text-sky-300">{row.admin}</td>
                    <td className="px-5 py-2 text-slate-400">{row.member}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
