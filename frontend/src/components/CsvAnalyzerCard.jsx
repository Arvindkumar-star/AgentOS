import { useState } from 'react'
import { BarChart3, Calculator } from 'lucide-react'
import { useApp } from '../context/AppContext'
import { api } from '../lib/api'
import { Badge } from './Badge'

const SAMPLE_CSV = `Employee,Department,Expense
Rahul,Engineering,4500
Priya,Marketing,7200
Amit,HR,3000
Sneha,Finance,12500`

function localAnalyzeCsv(csvText, policyThreshold) {
  const lines = csvText
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean)
  if (lines.length < 2) return { ok: false, error: 'CSV must include a header row and at least one data row.' }

  const headers = lines[0].split(',').map((h) => h.trim())
  const valIdx = headers.findIndex((h) => /expense|amount|spend|cost|total|value|sales|revenue/i.test(h))
  const grpIdx = headers.findIndex((h) => /department|dept|category|team|region/i.test(h))
  const lblIdx = headers.findIndex((h) => /employee|name|person|item/i.test(h))
  const useVal = valIdx >= 0 ? valIdx : headers.length - 1
  const useLbl = lblIdx >= 0 ? lblIdx : 0

  const rows = []
  const groupTotals = {}
  const values = []

  for (let i = 1; i < lines.length; i++) {
    const cols = lines[i].split(',').map((c) => c.trim())
    const num = Number((cols[useVal] || '').replace(/[^0-9.-]/g, ''))
    if (Number.isNaN(num)) continue
    const label = cols[useLbl] || `Row ${i}`
    const group = grpIdx >= 0 ? cols[grpIdx] || 'Unassigned' : 'All'
    values.push(num)
    groupTotals[group] = (groupTotals[group] || 0) + num
    rows.push({ label, group, value: num })
  }

  if (values.length === 0) return { ok: false, error: 'No valid numeric values found.' }

  const total = values.reduce((a, b) => a + b, 0)
  const average = total / values.length
  const min = Math.min(...values)
  const max = Math.max(...values)
  const cutoff = policyThreshold !== null && policyThreshold !== '' ? Number(policyThreshold) : null
  const flagged = cutoff !== null ? rows.filter((r) => r.value > cutoff).sort((a, b) => b.value - a.value) : []

  return {
    ok: true,
    currency: 'INR',
    row_count: values.length,
    total,
    average,
    min,
    max,
    group_totals: groupTotals,
    threshold_used: cutoff,
    flagged_count: flagged.length,
    flagged_records: flagged,
  }
}

export function CsvAnalyzerCard() {
  const { isPreview, token, activeOrgId } = useApp()
  const [csvText, setCsvText] = useState(SAMPLE_CSV)
  const [threshold, setThreshold] = useState('5000')
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)

  const handleFile = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const text = await file.text()
    setCsvText(text)
  }

  const runAnalysis = async () => {
    setRunning(true)
    try {
      const parsedThreshold = threshold.trim() === '' ? null : Number(threshold)
      if (!isPreview && token && activeOrgId) {
        const res = await api.analyzeCsv(token, activeOrgId, {
          csv_text: csvText,
          dataset_name: 'uploaded_dataset.csv',
          policy_threshold: parsedThreshold,
          currency: 'INR',
        })
        setResult(res)
      } else {
        setResult(localAnalyzeCsv(csvText, parsedThreshold))
      }
    } catch (err) {
      setResult({ ok: false, error: err.message })
    } finally {
      setRunning(false)
    }
  }

  const maxGroup = result?.group_totals
    ? Math.max(...Object.values(result.group_totals), 1)
    : 1

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:p-5 space-y-4">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2 min-w-0">
          <Calculator className="h-4 w-4 text-indigo-400 shrink-0" />
          <h2 className="text-sm font-semibold">Data Analyst — Deterministic CSV Analyzer</h2>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            onClick={() => setCsvText(SAMPLE_CSV)}
            className="text-xs rounded-md border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800"
          >
            Load Sample Expenses
          </button>
          <label className="text-xs rounded-md border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 cursor-pointer">
            Upload .csv
            <input type="file" accept=".csv" onChange={handleFile} className="hidden" />
          </label>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-3">
        <textarea
          rows={5}
          value={csvText}
          onChange={(e) => setCsvText(e.target.value)}
          className="lg:col-span-3 rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
          placeholder="Paste CSV rows here..."
        />
        <div className="flex flex-col justify-between gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Policy Limit (INR)</label>
            <input
              type="number"
              value={threshold}
              onChange={(e) => setThreshold(e.target.value)}
              placeholder="5000"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            />
          </div>
          <button
            disabled={running}
            onClick={runAnalysis}
            className="w-full rounded-lg bg-indigo-600 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50 flex items-center justify-center gap-2"
          >
            <BarChart3 className="h-4 w-4" />
            {running ? 'Calculating...' : 'Run Deterministic Analysis'}
          </button>
        </div>
      </div>

      {result && !result.ok && (
        <p className="text-xs text-rose-400">{result.error}</p>
      )}

      {result && result.ok && (
        <div className="space-y-4 pt-2 border-t border-slate-800">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <p className="text-[11px] text-slate-400">Total</p>
              <p className="text-lg font-semibold text-slate-100">
                ₹{Number(result.total).toLocaleString()}
              </p>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <p className="text-[11px] text-slate-400">Average</p>
              <p className="text-lg font-semibold text-slate-100">
                ₹{Math.round(result.average).toLocaleString()}
              </p>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <p className="text-[11px] text-slate-400">Rows Analyzed</p>
              <p className="text-lg font-semibold text-slate-100">{result.row_count}</p>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <p className="text-[11px] text-slate-400">Flagged Above Limit</p>
              <p className="text-lg font-semibold text-amber-300">{result.flagged_count}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
              <p className="text-xs font-semibold text-slate-300">Department Breakdown</p>
              {Object.entries(result.group_totals || {}).map(([dept, amt]) => (
                <div key={dept} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-300">{dept}</span>
                    <span className="text-slate-400">₹{Number(amt).toLocaleString()}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-indigo-500"
                      style={{ width: `${Math.max(4, (amt / maxGroup) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4 space-y-2">
              <p className="text-xs font-semibold text-slate-300">Flagged Records</p>
              {result.flagged_records?.length > 0 ? (
                result.flagged_records.map((r, i) => (
                  <div key={i} className="flex items-center justify-between text-xs border-b border-slate-800/70 pb-1.5 last:border-0">
                    <span className="text-slate-200 font-medium">{r.label} ({r.group})</span>
                    <Badge tone="amber">₹{Number(r.value).toLocaleString()}</Badge>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500">No records exceeded the configured threshold.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

