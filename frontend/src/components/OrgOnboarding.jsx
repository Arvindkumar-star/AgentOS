import { useState } from 'react'
import { Building2, X } from 'lucide-react'
import { useApp } from '../context/AppContext'

function toSlug(name) {
  return name
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
}

export function OrgOnboarding({ onClose, standalone = false }) {
  const { createOrganization } = useApp()
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleNameChange = (val) => {
    setName(val)
    setSlug(toSlug(val))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const cleanName = name.trim()
    const cleanSlug = toSlug(slug || cleanName)
    if (cleanName.length < 2 || cleanSlug.length < 2) {
      setError('Please enter a valid organization name (at least 2 characters).')
      return
    }
    setSubmitting(true)
    try {
      await createOrganization({ name: cleanName, slug: cleanSlug })
      if (onClose) onClose()
    } catch (err) {
      setError(err.message || 'Could not create organization.')
    } finally {
      setSubmitting(false)
    }
  }

  const card = (
    <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 space-y-5 shadow-2xl">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold">Create Organization Workspace</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              You will be assigned <code>super_admin</code> via the trusted onboarding flow.
            </p>
          </div>
        </div>
        {onClose && !standalone && (
          <button
            type="button"
            onClick={onClose}
            className="text-slate-400 hover:text-slate-200 p-1"
            aria-label="Close"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Organization Name
          </label>
          <input
            value={name}
            onChange={(e) => handleNameChange(e.target.value)}
            placeholder="e.g. Nexora Technologies"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-indigo-500"
            required
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Workspace Slug
          </label>
          <input
            value={slug}
            onChange={(e) => setSlug(toSlug(e.target.value))}
            placeholder="nexora-technologies"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
            required
          />
          <p className="text-[11px] text-slate-500 mt-1">
            Lowercase letters, numbers, and hyphens only. Used to isolate your tenant boundary.
          </p>
        </div>

        {error && <p className="text-xs text-rose-400">{error}</p>}

        <button
          disabled={submitting}
          type="submit"
          className="w-full rounded-lg bg-indigo-600 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {submitting ? 'Creating workspace...' : 'Create Workspace'}
        </button>
      </form>
    </div>
  )

  if (standalone) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950 p-6">
        {card}
      </div>
    )
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      {card}
    </div>
  )
}

