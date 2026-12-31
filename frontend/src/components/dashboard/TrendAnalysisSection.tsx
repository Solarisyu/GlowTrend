import {
  lazy,
  Suspense,
} from 'react'
import { LineChart } from 'lucide-react'
import type {
  DashboardTrends,
  TrendGranularity,
} from '../../types/api'
import { EmptyState } from '../common/EmptyState'
import { SegmentedControl } from './SegmentedControl'

const TrendCharts = lazy(() =>
  import('./TrendCharts').then((module) => ({
    default: module.TrendCharts,
  })),
)

interface TrendAnalysisSectionProps {
  trends: DashboardTrends
  granularity: TrendGranularity
  isRefreshing: boolean
  onGranularityChange: (
    value: TrendGranularity,
  ) => void
}

export function TrendAnalysisSection({
  trends,
  granularity,
  isRefreshing,
  onGranularityChange,
}: TrendAnalysisSectionProps) {
  const partialLabel =
    trends.partial_periods.length > 0
      ? trends.partial_periods.join('、')
      : null

  return (
    <section className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Trends
          </p>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
            时间趋势
          </h2>
          <p className="mt-1.5 max-w-2xl text-xs leading-6 text-ink-500">
            查看评论数量、平均评分与推荐率随时间的变化。
            年度/月度切换会重新请求 Dashboard API。
          </p>
        </div>

        <SegmentedControl
          options={[
            { value: 'year', label: '年度' },
            { value: 'month', label: '月度' },
          ]}
          value={granularity}
          onChange={onGranularityChange}
          disabled={isRefreshing}
          ariaLabel="趋势统计粒度"
        />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2 text-[11px] text-ink-400">
        <span>带 * 的周期为不完整周期</span>
        {partialLabel ? (
          <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 font-semibold text-amber-700">
            不完整周期：{partialLabel}
          </span>
        ) : null}
        <span>
          推荐率仅统计具有明确推荐状态的评论；覆盖率分母为全部评论。
        </span>
      </div>

      {trends.items.length === 0 ? (
        <EmptyState
          className="mt-4"
          icon={<LineChart size={22} />}
          title="暂无趋势数据"
          description="当前统计粒度下没有可展示的评论趋势。"
        />
      ) : (
        <Suspense
          fallback={
            <div className="mt-4 space-y-4">
              <div className="h-80 animate-pulse rounded-2xl border border-line bg-[#fbfaff]" />
              <div className="h-72 animate-pulse rounded-2xl border border-line bg-[#fbfaff]" />
            </div>
          }
        >
          <TrendCharts trends={trends} />
        </Suspense>
      )}
    </section>
  )
}
