import { Info } from 'lucide-react'
import type {
  DashboardBrands,
  DashboardCategories,
  DashboardOverview,
  DashboardProducts,
} from '../../types/api'
import { formatNumber } from '../../utils/format'

interface DashboardNotesProps {
  overview: DashboardOverview
  brands: DashboardBrands
  products: DashboardProducts
  categories: DashboardCategories
}

export function DashboardNotes({
  overview,
  brands,
  products,
  categories,
}: DashboardNotesProps) {
  const dateRange =
    overview.review_date_min && overview.review_date_max
      ? `${overview.review_date_min} 至 ${overview.review_date_max}`
      : '暂无评论日期数据'

  const notes = [
    `数据时间范围为 ${dateRange}，属于历史数据集，不代表当前实时市场表现。`,
    '品牌产品数量包含没有评论的产品；品牌与品类平均评分使用评论数量加权口径。',
    `品牌评分榜最低评论门槛为 ${formatNumber(brands.rating_min_reviews)} 条；产品评分榜最低评论门槛为 ${formatNumber(products.rating_min_reviews)} 条。`,
    categories.note,
    '评论趋势中的推荐率只统计具有明确推荐状态的评论；推荐数据覆盖率的分母为全部评论。',
  ]

  return (
    <section className="rounded-3xl border border-line bg-white p-5 shadow-soft sm:p-6">
      <div className="flex items-center gap-2">
        <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-50 text-brand-600">
          <Info size={15} />
        </span>
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Data notes
          </p>
          <h2 className="text-sm font-semibold text-ink-950">
            数据口径与限制
          </h2>
        </div>
      </div>
      <ul className="mt-4 grid gap-2 sm:grid-cols-2">
        {notes.map((note) => (
          <li
            key={note}
            className="flex gap-2 text-xs leading-6 text-ink-500"
          >
            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-300" />
            <span>{note}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
