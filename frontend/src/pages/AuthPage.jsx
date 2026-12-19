import { useState } from 'react'
import {
  ArrowRight,
  BarChart3,
  Bot,
  Eye,
  EyeOff,
  FileSearch,
  Loader2,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  User,
} from 'lucide-react'
import { useApp } from '../context/AppContext'
import { isSupabaseConfigured, supabase } from '../lib/supabase'

const HIGHLIGHTS = [
  {
    icon: Sparkles,
    title: 'Supervisor Orchestration',
    desc: 'Plans tasks, coordinates specialized agents in parallel, and validates results.',
  },
  {
    icon: FileSearch,
    title: 'Grounded RAG + Citations',
    desc: 'Searches isolated company policies in Supabase pgvector with source citations.',
  },
  {
    icon: BarChart3,
    title: 'Deterministic Analytics',
    desc: 'Exact Python calculations on CSV datasets with instant anomaly detection.',
  },
  {
    icon: ShieldCheck,
    title: 'Enterprise RBAC & Approvals',
    desc: 'Tenant isolation, audit logs, and human approval before sensitive emails.',
  },
]

export function AuthPage() {
  const { enterPreviewMode, authError, setAuthError } = useApp()
  const [isSignUp, setIsSignUp] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [message, setMessage] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setAuthError('')
    setMessage('')
    if (!supabase) return

    setSubmitting(true)
    try {
      if (isSignUp) {
        const { error } = await supabase.auth.signUp({
          email,
          password,
          options: { data: { full_name: fullName } },
        })
        if (error) setAuthError(error.message)
        else setMessage('Account created! Check your email to confirm, then sign in.')
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email, password })
        if (error) setAuthError(error.message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-slate-950 text-slate-100">
      {/* Left Hero Banner (Desktop lg+) */}
      <section className="hidden lg:flex lg:col-span-7 relative flex-col justify-between overflow-hidden border-r border-slate-800/70 bg-gradient-to-br from-slate-950 via-indigo-950/40 to-slate-950 p-12 xl:p-16">
        <div className="absolute inset-0 auth-grid-bg opacity-70 pointer-events-none" />
        <div className="absolute -top-32 -left-24 h-96 w-96 rounded-full bg-indigo-600/20 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 right-0 h-80 w-80 rounded-full bg-violet-600/15 blur-3xl pointer-events-none" />

        {/* Brand mark */}
        <div className="relative flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-white shadow-lg shadow-indigo-500/25">
            <Bot className="h-5 w-5" />
          </div>
          <span className="font-display text-lg font-bold tracking-tight">AgentOS</span>
          <span className="ml-1 inline-flex items-center rounded-full border border-indigo-400/30 bg-indigo-500/10 px-2.5 py-0.5 text-[11px] font-medium text-indigo-300">
            Enterprise AI
          </span>
        </div>

        {/* Hero copy */}
        <div className="relative max-w-xl space-y-8 my-auto py-8">
          <div className="space-y-4">
            <h1 className="font-display text-4xl xl:text-5xl font-extrabold tracking-tight leading-[1.12] text-white">
              Your AI Workforce,{' '}
              <span className="bg-gradient-to-r from-indigo-400 via-violet-300 to-sky-300 bg-clip-text text-transparent">
                Orchestrated &amp; Secure.
              </span>
            </h1>
            <p className="text-base text-slate-300/90 leading-relaxed">
              Replace disconnected chatbots with a collaborative multi-agent platform built for
              company policies, structured data analysis, automated reports, and strict access control.
            </p>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {HIGHLIGHTS.map(({ icon: Icon, title, desc }) => (
              <div
                key={title}
                className="rounded-xl border border-slate-800/80 bg-slate-900/50 backdrop-blur p-4 space-y-1.5"
              >
                <div className="flex items-center gap-2 text-indigo-300">
                  <Icon className="h-4 w-4 shrink-0" />
                  <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Footer stack strip */}
        <div className="relative flex items-center justify-between gap-4 text-xs text-slate-400 border-t border-slate-800/70 pt-5">
          <span>Supabase PostgreSQL &amp; pgvector</span>
          <span className="h-1 w-1 rounded-full bg-slate-600" />
          <span>Groq LLM Inference</span>
          <span className="h-1 w-1 rounded-full bg-slate-600" />
          <span>Multi-Tenant RLS</span>
        </div>
      </section>

      {/* Right Auth Column */}
      <section className="lg:col-span-5 relative flex flex-col items-center justify-center p-5 sm:p-8 overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-indigo-950/25 via-transparent to-slate-950 lg:hidden pointer-events-none" />
        <div className="relative w-full max-w-md space-y-6">
          {/* Compact Mobile/Tablet Banner */}
          <div className="lg:hidden rounded-2xl border border-indigo-500/25 bg-gradient-to-r from-indigo-950/70 via-slate-900/80 to-violet-950/60 p-5 text-center space-y-2">
            <div className="mx-auto h-11 w-11 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-white shadow-lg shadow-indigo-500/25">
              <Bot className="h-6 w-6" />
            </div>
            <h1 className="font-display text-2xl font-extrabold tracking-tight text-white">
              AgentOS
            </h1>
            <p className="text-xs text-slate-300 leading-relaxed">
              Autonomous Multi-Agent Enterprise Workforce Platform
            </p>
          </div>

          {/* Sign-In / Sign-Up Card */}
          <div className="rounded-2xl border border-slate-800/90 bg-slate-900/75 backdrop-blur-xl p-6 sm:p-8 space-y-6 shadow-2xl shadow-black/40">
            <div className="space-y-1.5">
              <h2 className="font-display text-xl sm:text-2xl font-bold tracking-tight text-white">
                {isSignUp ? 'Create your account' : 'Welcome back'}
              </h2>
              <p className="text-xs sm:text-sm text-slate-400">
                {isSignUp
                  ? 'New accounts register as member by default.'
                  : 'Sign in to access your organization workspace.'}
              </p>
            </div>

            {isSupabaseConfigured ? (
              <form onSubmit={handleSubmit} className="space-y-4">
                {isSignUp && (
                  <div className="space-y-1.5">
                    <label className="block text-xs font-medium text-slate-300">Full name</label>
                    <div className="relative">
                      <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500 pointer-events-none" />
                      <input
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Rahul Verma"
                        className="w-full rounded-xl border border-slate-700/80 bg-slate-950/90 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 transition"
                        required
                      />
                    </div>
                  </div>
                )}

                <div className="space-y-1.5">
                  <label className="block text-xs font-medium text-slate-300">Work email</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500 pointer-events-none" />
                    <input
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@company.com"
                      autoComplete="email"
                      className="w-full rounded-xl border border-slate-700/80 bg-slate-950/90 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 transition"
                      required
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="block text-xs font-medium text-slate-300">Password</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500 pointer-events-none" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Enter your password"
                      autoComplete={isSignUp ? 'new-password' : 'current-password'}
                      className="w-full rounded-xl border border-slate-700/80 bg-slate-950/90 pl-10 pr-11 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 transition"
                      required
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      title={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800/80 transition"
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" />
                      ) : (
                        <Eye className="h-4 w-4" />
                      )}
                    </button>
                  </div>
                </div>

                {authError && (
                  <p className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                    {authError}
                  </p>
                )}
                {message && (
                  <p className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
                    {message}
                  </p>
                )}

                <button
                  disabled={submitting}
                  type="submit"
                  className="w-full rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-60 flex items-center justify-center gap-2 transition"
                >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      {isSignUp ? 'Creating account…' : 'Signing in…'}
                    </>
                  ) : (
                    <>
                      {isSignUp ? 'Create Account' : 'Sign In'}
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setAuthError('')
                    setMessage('')
                    setIsSignUp((s) => !s)
                  }}
                  className="w-full text-xs text-slate-400 hover:text-indigo-300 transition"
                >
                  {isSignUp ? 'Already have an account? Sign in' : "Don't have an account? Sign up"}
                </button>
              </form>
            ) : (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200 leading-relaxed">
                Supabase Auth keys are not set in <code>frontend/.env</code> yet. You can explore the full UI right now in Preview Mode.
              </div>
            )}

            <div className="relative flex items-center">
              <div className="flex-1 border-t border-slate-800" />
              <span className="px-3 text-[11px] uppercase tracking-wider text-slate-500">or</span>
              <div className="flex-1 border-t border-slate-800" />
            </div>

            <button
              type="button"
              onClick={enterPreviewMode}
              className="w-full rounded-xl border border-slate-700/90 bg-slate-950/70 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800/80 hover:border-indigo-500/40 transition"
            >
              Explore in Preview Mode (Nexora Demo)
            </button>
          </div>
        </div>
      </section>
    </div>
  )
}
