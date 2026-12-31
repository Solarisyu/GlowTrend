import { useMemo } from 'react'
import type { DashboardTrends } from '../../types/api'
import { EChart } from './EChart'
import {
  buildRecommendationOption,
  buildReviewRatingOption,
} from './chartOptions'

export function TrendCharts({
  trends,
}: {
  trends: DashboardTrends
}) {
  const reviewRatingOption = useMemo(
    () => buildReviewRatingOption(trends),
    [trends],
  )
  const recommendationOption = useMemo(
    () => buildRecommendationOption(trends),
    [trends],
  )

  return (
    <div className="mt-4 space-y-4">
      <div className="rounded-2xl border border-line bg-[#fcfbff] p-4">
        <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="text-xs font-semibold text-ink-800">
              评论数量与平均评分
            </p>
            <p className="mt-0.5 text-[11px] text-ink-400">
              左轴：评论数量 · 右轴：平均评分
            </p>
          </div>
        </div>
        <EChart
          option={reviewRatingOption}
          className="h-80 w-full"
          ariaLabel="评论数量与平均评分趋势图"
        />
      </div>

      <div className="rounded-2xl border border-line bg-[#fcfbff] p-4">
        <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="text-xs font-semibold text-ink-800">
              推荐率与推荐数据覆盖率
            </p>
            <p className="mt-0.5 text-[11px] text-ink-400">
              推荐率分母为具有明确推荐状态的评论；覆盖率分母为全部评论
            </p>
          </div>
        </div>
        <EChart
          option={recommendationOption}
          className="h-72 w-full"
          ariaLabel="推荐率趋势图"
        />
      </div>
    </div>
  )
}
