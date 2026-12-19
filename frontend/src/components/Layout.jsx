import { useState } from 'react'
import {
  Activity,
  Bot,
  FileText,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Plus,
  ShieldCheck,
} from 'lucide-react'
import { useApp } from '../context/AppContext'
import { Badge, roleTone } from './Badge'
import { OrgOnboarding } from './OrgOnboarding'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'chat', label: 'AI Workforce Chat', icon: MessageSquare },
  { id: 'activity', label: 'Agent Activity', icon: Activity },
  { id: 'knowledge', label: 'Knowledge Base', icon: FolderKanban },
  { id: 'reports', label: 'Reports', icon: FileText },
  { id: 'admin', label: 'Admin Dashboard', icon: ShieldCheck },
]

export function Layout({ activePage, onNavigate, children }) {
  const {
    org,
    activeRole,
    isPreview,
    previewRole,
    setPreviewRole,
    backendHealth,
    signOut,
    memberships,
    activeOrgId,
    setActiveOrgId,
    authError,
    setAuthError,
    loadingOrg,
  } = useApp()
  const [showNewOrg, setShowNewOrg] = useState(false)

  return (
    <div className="min-h-screen flex bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r border-slate-800/80 bg-slate-950 flex flex-col">
        <div className="p-5 border-b border-slate-800/80 flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <p className="font-semibold text-sm tracking-tight">AgentOS</p>
            <p className="text-xs text-slate-400 truncate max-w-[145px]">{org?.name}</p>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activePage === id
            return (
              <button
                key={id}
                onClick={() => onNavigate(id)}
                className={`w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? 'bg-indigo-600/15 text-indigo-300 border border-indigo-500/30'
                    : 'text-slate-400 hover:bg-slate-900 hover:text-slate-200 border border-transparent'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </button>
            )
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 space-y-3">
          {!isPreview && memberships.length > 1 && (
            <select
              value={activeOrgId}
              onChange={(e) => setActiveOrgId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200"
            >
              {memberships.map((m) => (
                <option key={m.organization_id} value={m.organization_id}>
                  {m.organization_name} ({m.role})
                </option>
              ))}
            </select>
          )}

          <button
            onClick={() => setShowNewOrg(true)}
            className="w-full flex items-center justify-center gap-1.5 rounded-lg border border-indigo-500/30 bg-indigo-500/10 px-3 py-1.5 text-xs font-medium text-indigo-300 hover:bg-indigo-500/20"
          >
            <Plus className="h-3.5 w-3.5" /> New Organization
          </button>

          {isPreview && (
            <div>
              <label className="block text-[11px] uppercase tracking-wider text-slate-500 mb-1.5">
                Preview Role (UI only)
              </label>
              <select
                value={previewRole}
                onChange={(e) => setPreviewRole(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
              >
                <option value="super_admin">super_admin</option>
                <option value="admin">admin</option>
                <option value="member">member</option>
              </select>
            </div>
          )}

          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>API Status</span>
            <Badge tone={backendHealth ? 'emerald' : 'slate'}>
              {backendHealth ? 'Online' : 'Offline'}
            </Badge>
          </div>

          <button
            onClick={signOut}
            className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-900"
          >
            <LogOut className="h-3.5 w-3.5" />
            {isPreview ? 'Exit Preview' : 'Sign Out'}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-slate-800/80 px-6 flex items-center justify-between bg-slate-950/80 backdrop-blur">
          <div className="flex items-center gap-3">
            <h1 className="text-sm font-semibold text-slate-200">
              {NAV_ITEMS.find((i) => i.id === activePage)?.label}
            </h1>
            <Badge tone={roleTone(activeRole)}>{activeRole}</Badge>
          </div>
          <div className="flex items-center gap-2">
            {isPreview ? (
              <Badge tone="amber">Preview Mode · Connect Supabase .env for live data</Badge>
            ) : (
              <Badge tone="emerald">Supabase Connected</Badge>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6 space-y-4">
          {authError && (
            <div className="max-w-6xl rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200 flex items-center justify-between gap-3">
              <span>{authError}</span>
              <button
                onClick={() => setAuthError('')}
                className="text-rose-300 hover:text-white underline shrink-0"
              >
                Dismiss
              </button>
            </div>
          )}
          {loadingOrg && (
            <p className="text-xs text-slate-400">Loading workspace data from Supabase...</p>
          )}
          {children}
        </main>
      </div>

      {showNewOrg && <OrgOnboarding onClose={() => setShowNewOrg(false)} />}
    </div>
  )
}

