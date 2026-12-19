import { useState } from 'react'
import { FileUp, Lock, Trash2 } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { CsvAnalyzerCard } from '../components/CsvAnalyzerCard'
import { Badge, statusTone } from '../components/Badge'

const DEPARTMENTS = ['All', 'HR', 'Finance', 'IT', 'Sales', 'General']

function titleFromFilename(name) {
  return name
    .replace(/\.[^.]+$/, '')
    .replace(/[_-]+/g, ' ')
    .trim()
}

export function KnowledgeBasePage() {
  const { documents, canManageAdmin, addDocument, deleteDocument, isPreview } = useApp()
  const [departmentFilter, setDepartmentFilter] = useState('All')
  const [title, setTitle] = useState('')
  const [department, setDepartment] = useState('Finance')
  const [category, setCategory] = useState('Policy')
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [feedback, setFeedback] = useState({ type: '', text: '' })

  const filtered =
    departmentFilter === 'All'
      ? documents
      : documents.filter((d) => d.department === departmentFilter)

  const handleFileChange = (e) => {
    const picked = e.target.files?.[0] || null
    setFile(picked)
    setFeedback({ type: '', text: '' })
    if (picked) {
      if (!title.trim()) {
        setTitle(titleFromFilename(picked.name))
      }
      if (picked.name.toLowerCase().endsWith('.csv')) {
        setCategory('Dataset')
      }
    }
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    setFeedback({ type: '', text: '' })

    if (!isPreview && !file) {
      setFeedback({ type: 'error', text: 'Please choose a file (.pdf, .docx, .txt, or .csv) first.' })
      return
    }

    const finalTitle = title.trim() || (file ? titleFromFilename(file.name) : '')
    if (!finalTitle) {
      setFeedback({ type: 'error', text: 'Please enter a document title or choose a file.' })
      return
    }

    setUploading(true)
    try {
      const created = await addDocument({
        title: finalTitle,
        filename: file?.name || `${finalTitle.replace(/\s+/g, '_')}.pdf`,
        department,
        category,
        file,
      })
      setTitle('')
      setFile(null)
      e.target.reset()
      setFeedback({
        type: 'success',
        text: `Uploaded "${created.title}" — status: ${created.status}${
          created.chunk_count ? ` (${created.chunk_count} chunk${created.chunk_count === 1 ? '' : 's'} indexed)` : ''
        }.`,
      })
    } catch (err) {
      setFeedback({ type: 'error', text: err.message || 'Upload failed.' })
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-6xl">
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5">
        <div className="flex items-center justify-between gap-4 flex-wrap mb-4">
          <div>
            <h2 className="text-sm font-semibold">Upload Company Document</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Tenant-isolated storage path: <code>{'{organization_id}/{document_id}_{filename}'}</code>.
              RBAC is strictly enforced on the FastAPI backend and Supabase RLS.
            </p>
          </div>
          {!canManageAdmin && (
            <Badge tone="amber">
              <Lock className="h-3 w-3 mr-1" /> Admin / Super Admin only
            </Badge>
          )}
        </div>

        <form onSubmit={handleUpload} className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-3">
          <input
            disabled={!canManageAdmin || uploading}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Document title (auto-fills from file)"
            className="sm:col-span-2 xl:col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 disabled:opacity-50"
          />
          <select
            disabled={!canManageAdmin || uploading}
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 disabled:opacity-50"
          >
            {DEPARTMENTS.filter((d) => d !== 'All').map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
          <input
            disabled={!canManageAdmin || uploading}
            type="file"
            accept=".pdf,.docx,.txt,.csv"
            onChange={handleFileChange}
            className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-300 disabled:opacity-50 file:mr-2 file:rounded file:border-0 file:bg-slate-800 file:px-2 file:py-1 file:text-xs file:text-slate-200 hover:file:bg-slate-700"
          />
          <button
            disabled={!canManageAdmin || uploading}
            type="submit"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-40 flex items-center justify-center gap-2 transition"
          >
            <FileUp className="h-4 w-4" />
            {uploading ? 'Uploading...' : 'Upload'}
          </button>
        </form>
        {feedback.text && (
          <p
            className={`text-xs mt-3 ${
              feedback.type === 'error' ? 'text-rose-400' : 'text-emerald-400'
            }`}
          >
            {feedback.text}
          </p>
        )}
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        {DEPARTMENTS.map((dept) => (
          <button
            key={dept}
            onClick={() => setDepartmentFilter(dept)}
            className={`rounded-full px-3 py-1 text-xs font-medium border transition ${
              departmentFilter === dept
                ? 'bg-indigo-600/20 text-indigo-300 border-indigo-500/40'
                : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'
            }`}
          >
            {dept}
          </button>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/40 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-slate-500 border-b border-slate-800">
            <tr>
              <th className="px-5 py-3">Document</th>
              <th className="px-5 py-3">Department</th>
              <th className="px-5 py-3">Category</th>
              <th className="px-5 py-3">Chunks</th>
              <th className="px-5 py-3">Indexing Status</th>
              <th className="px-5 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-8 text-center text-sm text-slate-500">
                  No documents uploaded yet. Upload a PDF, DOCX, TXT, or CSV above to start building your knowledge base.
                </td>
              </tr>
            ) : (
              filtered.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-900/60">
                  <td className="px-5 py-3">
                    <p className="font-medium text-slate-200">{doc.title}</p>
                    <p className="text-xs text-slate-500">{doc.filename}</p>
                  </td>
                  <td className="px-5 py-3 text-slate-300">{doc.department}</td>
                  <td className="px-5 py-3 text-slate-400">{doc.category}</td>
                  <td className="px-5 py-3 text-slate-300">{doc.chunk_count}</td>
                  <td className="px-5 py-3 whitespace-nowrap">
                    <Badge tone={statusTone(doc.status)}>{doc.status}</Badge>
                  </td>
                  <td className="px-5 py-3 text-right whitespace-nowrap">
                    {canManageAdmin ? (
                      <button
                        onClick={() => deleteDocument(doc.id)}
                        className="inline-flex items-center gap-1 rounded-md border border-rose-500/30 px-2.5 py-1 text-xs text-rose-300 hover:bg-rose-500/10"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Delete
                      </button>
                    ) : (
                      <span className="text-xs text-slate-600">Read-only</span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <CsvAnalyzerCard />
    </div>
  )
}
