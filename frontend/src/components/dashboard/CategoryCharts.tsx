import { useMemo } from 'react'
import { BarChart3, Layers } from 'lucide-react'
import type { DashboardCategories } from '../../types/api'
import { EChart } from './EChart'
import {
  buildPrimaryCategoryOption,
  buildSecondaryCategoryOption,
} from './chartOptions'

export function CategoryCharts({
  categories,
}: {
  categories: DashboardCategories
}) {
  const primaryOption = useMemo(
    () =>
      buildPrimaryCategoryOption(
        categories.product_mix,
      ),
    [categories.product_mix],
  )
  const secondaryOption = useMemo(
    () =>
      buildSecondaryCategoryOption(
        categories.review_distribution,
      ),
    [categories.review_distribution],
  )

  return (
    <div className="mt-4 grid gap-4 xl:grid-cols-2">
      <div className="rounded-2xl border border-line bg-[#fcfbff] p-4">
        <div className="mb-2 flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-50 text-brand-600">
            <Layers size={15} />
          </span>
          <div>
            <p className="text-xs font-semibold text-ink-800">
              主品类产品数量
            </p>
            <p className="mt-0.5 text-[11px] text-ink-400">
              按 primary_category 汇总，包含无评论产品
            </p>
          </div>
        </div>
        <EChart
          option={primaryOption}
          className="h-80 w-full"
          ariaLabel="主品类产品数量柱状图"
        />
      </div>

      <div className="rounded-2xl border border-line bg-[#fcfbff] p-4">
        <div className="mb-2 flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-50 text-brand-600">
            <BarChart3 size={15} />
          </span>
          <div>
            <p className="text-xs font-semibold text-ink-800">
              二级品类评论分布
            </p>
            <p className="mt-0.5 text-[11px] text-ink-400">
              按 secondary_category 汇总，仅显示有评论的品类
            </p>
          </div>
        </div>
        <EChart
          option={secondaryOption}
          className="h-[400px] w-full"
          ariaLabel="二级品类评论分布条形图"
        />
      </div>
    </div>
  )
}
