import { Bot, Loader2 } from 'lucide-react'

export function TypingIndicator() {
  return (
    <div className="flex gap-3">
      <div className="mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-600">
        <Bot size={15} />
      </div>
      <div className="rounded-2xl rounded-tl-md border border-line bg-white px-4 py-3 shadow-soft">
        <div className="flex items-center gap-2 text-sm text-ink-600">
          <Loader2
            size={15}
            className="animate-spin text-brand-500"
          />
          Agent 正在分析问题并查询数据库
          <span className="flex items-center gap-1">
            <span className="h-1 w-1 animate-pulse rounded-full bg-brand-400" />
            <span
              className="h-1 w-1 animate-pulse rounded-full bg-brand-400"
              style={{ animationDelay: '120ms' }}
            />
            <span
              className="h-1 w-1 animate-pulse rounded-full bg-brand-400"
              style={{ animationDelay: '240ms' }}
            />
          </span>
        </div>
        <p className="mt-1 text-[11px] text-ink-400">
          可能需要选择工具、生成并校验 SQL，请稍候。
        </p>
      </div>
    </div>
  )
}
