import { useEffect, useRef, useState } from 'react'
import { BookOpen, Bot, Loader2, Send, User } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { Badge, statusTone } from '../components/Badge'
import { MarkdownMessage } from '../components/MarkdownMessage'

const SAMPLE_PROMPTS = [
  'Analyze November expenses against our travel policy, identify unusual spending, and prepare a report.',
  'What is the maximum local travel reimbursement limit and annual leave policy?',
  "What is the CEO's private yacht allowance?",
]

export function ChatPage() {
  const { messages, chatProcessing, sendChatMessage } = useApp()
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  const latestPlanMsg = [...messages].reverse().find((m) => m.metadata?.task_plan?.length > 0)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, chatProcessing])

  const handleSubmit = async (e) => {
    e.preventDefault()
    const trimmed = input.trim()
    if (!trimmed || chatProcessing) return
    setInput('')
    await sendChatMessage(trimmed)
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6 lg:h-[calc(100vh-8.5rem)] max-w-6xl">
      {/* Chat thread */}
      <div className="lg:col-span-2 flex flex-col rounded-xl border border-slate-800 bg-slate-900/40 overflow-hidden min-h-[60vh] lg:min-h-0">
        <div className="flex-1 overflow-y-auto p-3.5 sm:p-5 space-y-4">
          {messages.map((msg) => {
            const isUser = msg.sender_type === 'user'
            return (
              <div key={msg.id} className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
                {!isUser && (
                  <div className="h-8 w-8 rounded-lg bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[88%] sm:max-w-[82%] rounded-xl px-3.5 sm:px-4 py-2.5 sm:py-3 text-sm break-words ${
                    isUser
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-900 border border-slate-800 text-slate-200'
                  }`}
                >
                  {!isUser && msg.agent_name && (
                    <p className="text-[11px] uppercase tracking-wider text-indigo-400 font-medium mb-1">
                      {msg.agent_name} agent
                    </p>
                  )}
                  {isUser ? (
                    <p className="leading-relaxed whitespace-pre-line">{msg.content}</p>
                  ) : (
                    <MarkdownMessage content={msg.content} />
                  )}
                  {msg.metadata?.selected_agents?.length > 1 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {msg.metadata.selected_agents.map((a) => (
                        <Badge key={a} tone="indigo">
                          {a}
                        </Badge>
                      ))}
                    </div>
                  )}
                  {msg.metadata?.citations?.length > 0 && (
                    <div className="mt-2.5 pt-2 border-t border-slate-800 flex flex-wrap items-center gap-1.5">
                      <BookOpen className="h-3.5 w-3.5 text-sky-400" />
                      {msg.metadata.citations.map((c, idx) => (
                        <Badge key={idx} tone="sky">
                          {c.document}
                          {c.page ? ` · p.${c.page}` : ''}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
                {isUser && (
                  <div className="h-8 w-8 rounded-lg bg-slate-800 flex items-center justify-center text-slate-300 shrink-0">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            )
          })}

          {chatProcessing && (
            <div className="flex gap-3 justify-start">
              <div className="h-8 w-8 rounded-lg bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0">
                <Loader2 className="h-4 w-4 animate-spin" />
              </div>
              <div className="rounded-xl px-4 py-3 text-sm bg-slate-900 border border-indigo-500/30 text-indigo-200 flex items-center gap-2.5">
                <span className="inline-flex gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-bounce" />
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-bounce [animation-delay:120ms]" />
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-bounce [animation-delay:240ms]" />
                </span>
                <span>Supervisor Agent is coordinating specialized agents…</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-slate-800 p-3 sm:p-4 space-y-3 bg-slate-950/60">
          <div className="flex gap-2 overflow-x-auto pb-1 sm:flex-wrap sm:overflow-visible">
            {SAMPLE_PROMPTS.map((p) => (
              <button
                key={p}
                disabled={chatProcessing}
                onClick={() => setInput(p)}
                className="shrink-0 sm:shrink text-left text-xs rounded-full border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-300 hover:border-indigo-500/60 hover:text-indigo-200 transition disabled:opacity-40 max-w-[260px] sm:max-w-none truncate sm:whitespace-normal"
              >
                {p}
              </button>
            ))}
          </div>
          <form onSubmit={handleSubmit} className="flex gap-2">
            <input
              disabled={chatProcessing}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Assign a task to the Supervisor Agent..."
              className="flex-1 min-w-0 rounded-lg border border-slate-700 bg-slate-900 px-3 sm:px-3.5 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 disabled:opacity-50"
            />
            <button
              disabled={chatProcessing || !input.trim()}
              type="submit"
              className="rounded-lg bg-indigo-600 px-3 sm:px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 flex items-center gap-2 shrink-0 disabled:opacity-50"
            >
              {chatProcessing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
              <span className="hidden sm:inline">{chatProcessing ? 'Thinking…' : 'Send'}</span>
            </button>
          </form>
        </div>
      </div>

      {/* Live Task Plan Panel */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4 sm:p-5 overflow-y-auto">
        <h3 className="text-sm font-semibold">Supervisor Execution Plan</h3>
        <p className="text-xs text-slate-400 mt-1">
          Structured task breakdown shared via LangGraph state.
        </p>

        {chatProcessing ? (
          <div className="mt-4 rounded-lg border border-indigo-500/30 bg-indigo-500/5 p-3 text-xs text-indigo-300 flex items-center gap-2">
            <Loader2 className="h-3.5 w-3.5 animate-spin shrink-0" />
            <span>Building execution plan & running assigned agents…</span>
          </div>
        ) : latestPlanMsg ? (
          <div className="mt-4 space-y-3">
            {latestPlanMsg.metadata.task_plan.map((step) => (
              <div key={step.step} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-indigo-300">
                    Step {step.step} · {step.agent}
                  </span>
                  <Badge tone={statusTone(step.status)}>{step.status}</Badge>
                </div>
                <p className="text-xs text-slate-300 mt-1.5">{step.action}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500 mt-6">
            Send a request to see how the Supervisor Agent decomposes it across specialized agents.
          </p>
        )}
      </div>
    </div>
  )
}
