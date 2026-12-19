import { Bot, Wrench } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { Badge, statusTone } from '../components/Badge'

export function ActivityPage() {
  const { agents, tasks } = useApp()

  return (
    <div className="space-y-6 max-w-6xl">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {agents.map((agent) => (
          <div key={agent.name} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="h-9 w-9 rounded-lg bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
                  <Bot className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold">{agent.title}</h3>
                  <p className="text-xs text-slate-400">{agent.phase} wiring</p>
                </div>
              </div>
              <Badge tone={agent.enabled ? 'emerald' : 'slate'}>
                {agent.enabled ? 'Enabled' : 'Disabled'}
              </Badge>
            </div>
            <p className="text-xs text-slate-300 mt-3 leading-relaxed">{agent.description}</p>
            <div className="mt-4 flex flex-wrap gap-1.5 items-center">
              <Wrench className="h-3.5 w-3.5 text-slate-500 mr-1" />
              {(agent.configured_tools || agent.tools || []).map((t) => (
                <Badge key={t} tone="slate">
                  {t}
                </Badge>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-800">
          <h3 className="text-sm font-semibold">Workflow Execution Log</h3>
        </div>
        <div className="divide-y divide-slate-800/70">
          {tasks.length === 0 ? (
            <p className="p-5 text-sm text-slate-500">No workflows executed yet.</p>
          ) : (
            tasks.map((task) => (
              <div key={task.id} className="p-4 sm:p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 sm:gap-4">
                  <p className="text-sm font-medium text-slate-200 break-words min-w-0">{task.user_query}</p>
                  <Badge tone={statusTone(task.status)}>{task.status}</Badge>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
                  {(task.task_plan || []).map((step) => (
                    <div key={step.step} className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5">
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-indigo-300 font-medium">{step.agent}</span>
                        <span className="text-slate-500">#{step.step}</span>
                      </div>
                      <p className="text-xs text-slate-300 mt-1">{step.action}</p>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}

