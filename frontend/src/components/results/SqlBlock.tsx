import { useState } from 'react'
import {
  Check,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
} from 'lucide-react'
import { copyText } from '../../utils/format'

interface SqlBlockProps {
  sql: string
  defaultOpen?: boolean
}

export function SqlBlock({
  sql,
  defaultOpen = true,
}: SqlBlockProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen)
  const [copied, setCopied] = useState(false)

  const handleCopy = async () => {
    const success = await copyText(sql)

    if (!success) {
      return
    }

    setCopied(true)
    window.setTimeout(() => setCopied(false), 1800)
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-[#fbfaff]">
      <div className="flex items-center justify-between gap-3 border-b border-line/80 px-4 py-3">
        <button
          type="button"
          className="flex items-center gap-2 rounded-lg text-xs font-semibold text-ink-600 transition hover:text-brand-700"
          onClick={() => setIsOpen((previous) => !previous)}
          aria-expanded={isOpen}
        >
          <Code2 size={15} />
          SQL 语句
          {isOpen ? (
            <ChevronUp size={14} />
          ) : (
            <ChevronDown size={14} />
          )}
        </button>
        <button
          type="button"
          className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-[11px] font-semibold text-ink-500 transition hover:bg-white hover:text-brand-700"
          onClick={() => void handleCopy()}
          aria-label="复制 SQL"
        >
          {copied ? (
            <>
              <Check size={13} />
              已复制
            </>
          ) : (
            <>
              <Copy size={13} />
              复制 SQL
            </>
          )}
        </button>
      </div>
      {isOpen ? (
        <pre className="scrollbar-thin max-h-80 overflow-auto whitespace-pre-wrap break-words p-4 font-mono text-[12.5px] leading-relaxed text-ink-700">
          {sql}
        </pre>
      ) : null}
    </div>
  )
}
