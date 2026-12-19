/**
 * Lightweight, XSS-safe Markdown renderer (pure React JSX — no dangerouslySetInnerHTML).
 * Supports headings, bullet & numbered lists, **bold**, *italic*, `code`, and source tags.
 */

function renderInline(text) {
  if (!text) return null
  // Split on **bold**, `code`, *italic*, and 【Source N】 / [Source N: ...]
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*|【Source\s+\d+[^】]*】|\[Source\s+\d+[^\]]*\])/g
  const parts = text.split(pattern)

  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      )
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-xs text-indigo-200"
        >
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return (
        <em key={idx} className="italic text-slate-200">
          {part.slice(1, -1)}
        </em>
      )
    }
    if (
      (part.startsWith('【Source') && part.endsWith('】')) ||
      (part.startsWith('[Source') && part.endsWith(']'))
    ) {
      const label = part.slice(1, -1).trim()
      return (
        <span
          key={idx}
          className="mx-0.5 inline-flex items-center rounded bg-sky-500/15 border border-sky-500/30 px-1.5 py-0.5 text-[11px] font-medium text-sky-300 align-middle"
        >
          {label}
        </span>
      )
    }
    return part
  })
}

export function MarkdownMessage({ content }) {
  if (!content) return null
  const lines = content.replace(/\r\n/g, '\n').split('\n')
  const blocks = []
  let listType = null
  let listItems = []

  const flushList = () => {
    if (listItems.length === 0) return
    if (listType === 'ol') {
      blocks.push(
        <ol key={`ol-${blocks.length}`} className="list-decimal list-inside space-y-1.5 pl-1">
          {listItems.map((item, i) => (
            <li key={i} className="leading-relaxed">
              {renderInline(item)}
            </li>
          ))}
        </ol>,
      )
    } else {
      blocks.push(
        <ul key={`ul-${blocks.length}`} className="space-y-1.5 pl-1">
          {listItems.map((item, i) => (
            <li key={i} className="flex items-start gap-2 leading-relaxed">
              <span className="mt-2 h-1.5 w-1.5 rounded-full bg-indigo-400 shrink-0" />
              <span>{renderInline(item)}</span>
            </li>
          ))}
        </ul>,
      )
    }
    listItems = []
    listType = null
  }

  for (const rawLine of lines) {
    const line = rawLine.trim()
    if (!line) {
      flushList()
      continue
    }

    const headingMatch = line.match(/^#{1,3}\s+(.*)$/)
    if (headingMatch) {
      flushList()
      blocks.push(
        <h4 key={`h-${blocks.length}`} className="font-semibold text-white text-sm pt-1">
          {renderInline(headingMatch[1])}
        </h4>,
      )
      continue
    }

    const bulletMatch = line.match(/^(?:[-*•])\s+(.*)$/)
    if (bulletMatch) {
      if (listType && listType !== 'ul') flushList()
      listType = 'ul'
      listItems.push(bulletMatch[1])
      continue
    }

    const orderedMatch = line.match(/^\d+\.\s+(.*)$/)
    if (orderedMatch) {
      if (listType && listType !== 'ol') flushList()
      listType = 'ol'
      listItems.push(orderedMatch[1])
      continue
    }

    flushList()
    blocks.push(
      <p key={`p-${blocks.length}`} className="leading-relaxed">
        {renderInline(line)}
      </p>,
    )
  }
  flushList()

  return <div className="space-y-2">{blocks}</div>
}

