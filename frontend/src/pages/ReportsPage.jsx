import { useState } from 'react'
import { BookOpen, Download, FileCode2, FileText, Printer } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { Badge } from '../components/Badge'
import { MarkdownMessage } from '../components/MarkdownMessage'
import {
  downloadReportJson,
  downloadReportMarkdown,
  printReportPdf,
} from '../lib/exportReport'

export function ReportsPage() {
  const { reports, org } = useApp()
  const [selectedId, setSelectedId] = useState(reports[0]?.id || null)
  const selected = reports.find((r) => r.id === selectedId) || reports[0]
  const orgName = org?.name || 'AgentOS'

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 max-w-6xl">
      <div className="rounded-xl border border-slate-800 bg-slate-900/40 divide-y divide-slate-800/70 h-fit">
        <div className="px-4 py-3 text-xs uppercase tracking-wider text-slate-500 font-medium">
          Generated Reports ({reports.length})
        </div>
        {reports.length === 0 ? (
          <p className="p-4 text-xs text-slate-500">No reports generated yet.</p>
        ) : (
          reports.map((report) => (
            <button
              key={report.id}
              onClick={() => setSelectedId(report.id)}
              className={`w-full text-left p-4 transition ${
                selected?.id === report.id
                  ? 'bg-indigo-600/10 border-l-2 border-indigo-500'
                  : 'hover:bg-slate-900'
              }`}
            >
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-indigo-400 shrink-0" />
                <p className="text-sm font-medium text-slate-200 truncate">{report.title}</p>
              </div>
              <p className="text-xs text-slate-400 mt-1 line-clamp-2">{report.summary}</p>
            </button>
          ))
        )}
      </div>

      <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:p-6 space-y-5">
        {selected ? (
          <>
            <div className="border-b border-slate-800 pb-4 flex items-start justify-between gap-4 flex-wrap">
              <div className="min-w-0 flex-1">
                <Badge tone="emerald">Structured Report Output</Badge>
                <h2 className="text-lg sm:text-xl font-semibold mt-2 break-words">{selected.title}</h2>
                <div className="text-sm text-slate-400 mt-1">
                  <MarkdownMessage content={selected.summary} />
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  onClick={() => printReportPdf(selected, orgName)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 transition"
                >
                  <Printer className="h-3.5 w-3.5" />
                  PDF
                </button>
                <button
                  onClick={() => downloadReportMarkdown(selected, orgName)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 transition"
                >
                  <Download className="h-3.5 w-3.5" />
                  .md
                </button>
                <button
                  onClick={() => downloadReportJson(selected, orgName)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 transition"
                >
                  <FileCode2 className="h-3.5 w-3.5" />
                  .json
                </button>
              </div>
            </div>

            <div className="space-y-4">
              {(selected.sections || []).map((section) => (
                <div key={section.heading} className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
                  <h3 className="text-sm font-semibold text-indigo-300">{section.heading}</h3>
                  <div className="text-sm text-slate-300 mt-1.5">
                    <MarkdownMessage content={section.body} />
                  </div>
                </div>
              ))}
            </div>

            <div className="border-t border-slate-800 pt-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-300 mb-2">
                <BookOpen className="h-4 w-4 text-indigo-400" />
                Supporting Sources & Citations
              </div>
              <div className="flex flex-wrap gap-2">
                {(selected.citations || []).map((c, idx) => (
                  <Badge key={idx} tone="sky">
                    {c.document}
                    {c.page ? ` · p.${c.page}` : ''}
                    {c.section ? ` · ${c.section}` : ''}
                  </Badge>
                ))}
              </div>
            </div>
          </>
        ) : (
          <p className="text-sm text-slate-500">
            No reports generated yet. Ask the AI Workforce Chat to analyze data and prepare a report.
          </p>
        )}
      </div>
    </div>
  )
}
