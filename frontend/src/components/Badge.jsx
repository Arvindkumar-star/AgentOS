export function Badge({ children, tone = 'slate' }) {
  const tones = {
    slate: 'bg-slate-800 text-slate-300 border-slate-700',
    indigo: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
    emerald: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    rose: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    sky: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  }
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${tones[tone] || tones.slate}`}
    >
      {children}
    </span>
  )
}

export function roleTone(role) {
  if (role === 'super_admin') return 'indigo'
  if (role === 'admin') return 'sky'
  return 'slate'
}

export function statusTone(status) {
  if (status === 'indexed' || status === 'completed' || status === 'approved') return 'emerald'
  if (status === 'pending' || status === 'planning' || status === 'awaiting_approval') return 'amber'
  if (status === 'failed' || status === 'rejected') return 'rose'
  return 'slate'
}

