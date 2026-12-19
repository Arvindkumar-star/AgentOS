import { useState } from 'react'
import { Bot } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { isSupabaseConfigured, supabase } from '../lib/supabase'

export function AuthPage() {
  const { enterPreviewMode, authError, setAuthError } = useApp()
  const [isSignUp, setIsSignUp] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [message, setMessage] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setAuthError('')
    setMessage('')
    if (!supabase) return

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
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 p-6">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/70 p-8 space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto h-11 w-11 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400">
            <Bot className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-semibold">AgentOS</h1>
          <p className="text-xs text-slate-400">Autonomous Multi-Agent Enterprise Workforce Platform</p>
        </div>

        {isSupabaseConfigured ? (
          <form onSubmit={handleSubmit} className="space-y-3">
            {isSignUp && (
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full name"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
                required
              />
            )}
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@company.com"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              required
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              required
            />
            {authError && <p className="text-xs text-rose-400">{authError}</p>}
            {message && <p className="text-xs text-emerald-400">{message}</p>}
            <button
              type="submit"
              className="w-full rounded-lg bg-indigo-600 py-2 text-sm font-medium text-white hover:bg-indigo-500"
            >
              {isSignUp ? 'Create Account (default: member)' : 'Sign In'}
            </button>
            <button
              type="button"
              onClick={() => setIsSignUp((s) => !s)}
              className="w-full text-xs text-slate-400 hover:text-slate-200"
            >
              {isSignUp ? 'Already have an account? Sign in' : "Don't have an account? Sign up"}
            </button>
          </form>
        ) : (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
            Supabase Auth keys are not set in <code>frontend/.env</code> yet. You can explore the full UI right now in Preview Mode.
          </div>
        )}

        <button
          type="button"
          onClick={enterPreviewMode}
          className="w-full rounded-lg border border-slate-700 bg-slate-950 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800"
        >
          Explore in Preview Mode (Nexora Demo)
        </button>
      </div>
    </div>
  )
}

