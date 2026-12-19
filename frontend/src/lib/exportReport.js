/**
 * Client-side report export utilities (Markdown, JSON, and print-ready PDF).
 * All HTML content for the printable PDF view is strictly escaped to prevent XSS.
 */

function safeSlug(title) {
  return (title || 'agentos-report')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function simpleMarkdownToSafeHtml(text) {
  const escaped = escapeHtml(text || '')
  return escaped
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br />')
}

function triggerDownload(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export function downloadReportMarkdown(report, orgName = 'AgentOS') {
  const dateStr = report.created_at
    ? new Date(report.created_at).toLocaleString()
    : new Date().toLocaleString()

  const lines = [
    `# ${report.title}`,
    '',
    `**Organization:** ${orgName}  `,
    `**Generated:** ${dateStr}`,
    '',
    '---',
    '',
    ...(report.sections || []).flatMap((sec) => [`## ${sec.heading}`, '', sec.body, '']),
  ]

  if (report.citations?.length > 0) {
    lines.push('---', '', '## Supporting Sources', '')
    for (const c of report.citations) {
      const page = c.page ? ` (Page ${c.page})` : ''
      const section = c.section ? ` — ${c.section}` : ''
      lines.push(`- ${c.document}${page}${section}`)
    }
    lines.push('')
  }

  triggerDownload(lines.join('\n'), `${safeSlug(report.title)}.md`, 'text/markdown;charset=utf-8')
}

export function downloadReportJson(report, orgName = 'AgentOS') {
  const payload = {
    organization: orgName,
    exported_at: new Date().toISOString(),
    ...report,
  }
  triggerDownload(
    JSON.stringify(payload, null, 2),
    `${safeSlug(report.title)}.json`,
    'application/json;charset=utf-8',
  )
}

export function printReportPdf(report, orgName = 'AgentOS') {
  const win = window.open('', '_blank', 'width=900,height=700')
  if (!win) {
    alert('Please allow pop-ups for localhost:5173 to export the PDF report.')
    return
  }

  const dateStr = report.created_at
    ? new Date(report.created_at).toLocaleString()
    : new Date().toLocaleString()

  const sectionsHtml = (report.sections || [])
    .map(
      (sec) => `
        <section class="sec">
          <h2>${escapeHtml(sec.heading)}</h2>
          <p>${simpleMarkdownToSafeHtml(sec.body)}</p>
        </section>`,
    )
    .join('')

  const citationsHtml =
    report.citations?.length > 0
      ? `
        <section class="citations">
          <h3>Supporting Sources &amp; Citations</h3>
          <ul>
            ${report.citations
              .map((c) => {
                const page = c.page ? ` &middot; p.${escapeHtml(c.page)}` : ''
                const section = c.section ? ` &middot; ${escapeHtml(c.section)}` : ''
                return `<li><strong>${escapeHtml(c.document)}</strong>${page}${section}</li>`
              })
              .join('')}
          </ul>
        </section>`
      : ''

  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(report.title)}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; max-width: 780px; margin: 40px auto; padding: 0 24px; line-height: 1.6; }
    header { border-bottom: 2px solid #4f46e5; padding-bottom: 16px; margin-bottom: 24px; }
    .eyebrow { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: #4f46e5; font-weight: 600; margin: 0 0 6px; }
    h1 { font-size: 24px; margin: 0 0 6px; color: #0f172a; }
    .meta { font-size: 12px; color: #64748b; margin: 0; }
    .summary { background: #f8fafc; border-left: 4px solid #4f46e5; padding: 14px 18px; border-radius: 6px; margin-bottom: 24px; font-size: 14px; }
    .sec { margin-bottom: 20px; }
    .sec h2 { font-size: 15px; color: #1e293b; margin: 0 0 6px; }
    .sec p { font-size: 13.5px; color: #334155; margin: 0; }
    code { background: #f1f5f9; padding: 1px 5px; border-radius: 4px; font-size: 12px; }
    .citations { margin-top: 28px; padding-top: 16px; border-top: 1px solid #cbd5e1; }
    .citations h3 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; color: #475569; margin: 0 0 8px; }
    .citations ul { margin: 0; padding-left: 18px; font-size: 13px; color: #334155; }
    footer { margin-top: 36px; font-size: 11px; color: #94a3b8; text-align: center; }
    @media print { body { margin: 20px auto; } }
  </style>
</head>
<body>
  <header>
    <p class="eyebrow">${escapeHtml(orgName)} &middot; AgentOS Report</p>
    <h1>${escapeHtml(report.title)}</h1>
    <p class="meta">Generated on ${escapeHtml(dateStr)}</p>
  </header>
  <div class="summary">${simpleMarkdownToSafeHtml(report.summary)}</div>
  ${sectionsHtml}
  ${citationsHtml}
  <footer>Generated by AgentOS Multi-Agent Enterprise Workforce Platform</footer>
  <script>window.onload = function () { window.print(); };</script>
</body>
</html>`

  win.document.open()
  win.document.write(html)
  win.document.close()
}

