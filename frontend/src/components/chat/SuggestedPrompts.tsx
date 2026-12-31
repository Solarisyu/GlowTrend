import {
  ArrowUpRight,
  Sparkles,
} from 'lucide-react'

interface SuggestedPromptsProps {
  onSelect: (prompt: string) => void
  disabled?: boolean
}

const SUGGESTED_PROMPTS = [
  '查询数据库各表的数据量',
  '查看评论数量最多的前 5 个品牌',
  '按年份统计评论数量、平均评分和推荐率',
  '统计每个品牌的产品数量、评论数量和平均评分',
  '评论量前 5 个品牌中，平均评分最高的是谁？',
  '哪些产品的评论数量最多？',
]

export function SuggestedPrompts({
  onSelect,
  disabled = false,
}: SuggestedPromptsProps) {
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {SUGGESTED_PROMPTS.map((prompt) => (
        <button
          key={prompt}
          type="button"
          disabled={disabled}
          className="group flex items-start gap-3 rounded-2xl border border-line bg-white px-4 py-3 text-left text-sm transition hover:border-brand-200 hover:bg-brand-50/40 disabled:cursor-not-allowed disabled:opacity-50"
          onClick={() => onSelect(prompt)}
        >
          <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-brand-50 text-brand-600 transition group-hover:bg-white">
            <Sparkles size={14} />
          </span>
          <span className="flex-1 leading-6 text-ink-600 group-hover:text-ink-900">
            {prompt}
          </span>
          <ArrowUpRight
            size={15}
            className="mt-1 shrink-0 text-ink-300 transition group-hover:text-brand-500"
          />
        </button>
      ))}
    </div>
  )
}
