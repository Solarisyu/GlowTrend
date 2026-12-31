import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'
import {
  MessageSquareText,
  Package,
  Star,
  Tags,
} from 'lucide-react'
import type { DashboardOverview } from '../../types/api'
import { formatNumber } from '../../utils/format'
import { formatRating } from '../../utils/dashboard'

interface KpiCardProps {
  icon: LucideIcon
  label: string
  value: string
  description: string
  children?: ReactNode
}

function KpiCard({
  icon: Icon,
  label,
  value,
  description,
  children,
}: KpiCardProps) {
  return (
    <article className="rounded-3xl border border-line bg-white p-5 shadow-soft sm:p-6">
      <div className="flex items-center justify-between gap-3">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-50 text-brand-600">
          <Icon size={18} />
        </span>
        <span className="text-[10px] font-semibold uppercase tracking-[0.16em] text-ink-300">
          PostgreSQL
        </span>
      </div>
      <p className="mt-4 text-xs font-semibold text-ink-500">
        {label}
      </p>
      <p className="mt-1 text-2xl font-semibold tracking-tight text-ink-950 sm:text-3xl">
        {value}
      </p>
      <p className="mt-1.5 text-[11px] text-ink-400">
        {description}
      </p>
      {children}
    </article>
  )
}

export function DashboardKpis({
  overview,
}: {
  overview: DashboardOverview
}) {
  return (
    <section
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
      aria-label="数据总览指标"
    >
      <KpiCard
        icon={Tags}
        label="品牌数量"
        value={formatNumber(overview.brand_count)}
        description="全部品牌记录"
      />
      <KpiCard
        icon={Package}
        label="产品数量"
        value={formatNumber(overview.product_count)}
        description="包含没有任何评论的产品"
      >
        <div className="mt-3 grid grid-cols-2 gap-2 border-t border-line pt-3 text-[11px]">
          <div>
            <span className="block text-ink-400">
              有评论产品
            </span>
            <span className="mt-0.5 block font-semibold tabular-nums text-emerald-700">
              {formatNumber(
                overview.reviewed_product_count,
              )}
            </span>
          </div>
          <div>
            <span className="block text-ink-400">
              无评论产品
            </span>
            <span className="mt-0.5 block font-semibold tabular-nums text-ink-600">
              {formatNumber(
                overview.unreviewed_product_count,
              )}
            </span>
          </div>
        </div>
      </KpiCard>
      <KpiCard
        icon={MessageSquareText}
        label="评论数量"
        value={formatNumber(overview.review_count)}
        description="全部实际评论记录"
      />
      <KpiCard
        icon={Star}
        label="平均评分"
        value={formatRating(overview.average_rating)}
        description="按实际评论评分计算，满分 5 分"
      />
    </section>
  )
}
