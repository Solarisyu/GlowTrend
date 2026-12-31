import {
  lazy,
  Suspense,
} from 'react'
import {
  Info,
  Layers,
} from 'lucide-react'
import type { DashboardCategories } from '../../types/api'
import { EmptyState } from '../common/EmptyState'
import { CategoryTable } from './CategoryTable'

const CategoryCharts = lazy(() =>
  import('./CategoryCharts').then((module) => ({
    default: module.CategoryCharts,
  })),
)

export function CategoryAnalysisSection({
  categories,
}: {
  categories: DashboardCategories
}) {
  const isEmpty =
    categories.product_mix.length === 0 &&
    categories.review_distribution.length === 0

  return (
    <section className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
      <div>
        <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
          Categories
        </p>
        <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
          品类分析
        </h2>
        <p className="mt-1.5 max-w-3xl text-xs leading-6 text-ink-500">
          主品类用于观察产品结构；评论分布使用
          secondary_category，因为当前真实数据中评论仅覆盖
          Skincare 主品类产品。
        </p>
      </div>

      <div className="mt-4 flex items-start gap-2 rounded-2xl border border-amber-200 bg-amber-50/70 p-3 text-xs leading-6 text-amber-800">
        <Info size={15} className="mt-1 shrink-0" />
        <p>{categories.note}</p>
      </div>

      <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-ink-400">
        <span className="rounded-full border border-line bg-[#fbfaff] px-2.5 py-1">
          主品类 {categories.product_mix.length} 个
        </span>
        <span className="rounded-full border border-line bg-[#fbfaff] px-2.5 py-1">
          有评论二级品类{' '}
          {categories.review_distribution.length} 个
        </span>
      </div>

      {isEmpty ? (
        <EmptyState
          className="mt-4"
          icon={<Layers size={22} />}
          title="暂无品类数据"
          description="当前 Dashboard 响应没有品类产品数量或评论分布数据。"
        />
      ) : (
        <>
          <Suspense
            fallback={
              <div className="mt-4 grid gap-4 xl:grid-cols-2">
                <div className="h-80 animate-pulse rounded-2xl border border-line bg-[#fbfaff]" />
                <div className="h-[400px] animate-pulse rounded-2xl border border-line bg-[#fbfaff]" />
              </div>
            }
          >
            <CategoryCharts categories={categories} />
          </Suspense>

          <div className="mt-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-ink-800">
                二级品类评论分布明细
              </h3>
              <span className="text-[11px] text-ink-400">
                产品数、有评论产品、评论数与平均评分
              </span>
            </div>
            <CategoryTable
              items={categories.review_distribution}
            />
          </div>
        </>
      )}
    </section>
  )
}
