import {
  CalendarRange,
  History,
  RefreshCw,
} from 'lucide-react'
import type { DashboardOverview } from '../../types/api'
import { formatDateTime } from '../../utils/format'

interface DashboardHeaderProps {
  overview: DashboardOverview
  generatedAt: string
  isRefreshing: boolean
  onRefresh: () => void
}

export function DashboardHeader({
  overview,
  generatedAt,
  isRefreshing,
  onRefresh,
}: DashboardHeaderProps) {
  const dateRange =
    overview.review_date_min && overview.review_date_max
      ? `${overview.review_date_min} 至 ${overview.review_date_max}`
      : '暂无评论日期数据'

  return (
    <div className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Market Overview
          </p>
          <h2 className="mt-1 text-xl font-semibold tracking-tight text-ink-950 sm:text-2xl">
            美妆市场数据总览
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-ink-500">
            固定指标来自 FastAPI Dashboard API
            的确定性只读 SQL，不经过聊天 Agent 或
            Text-to-SQL。以下数字均来自当前 PostgreSQL 数据库。
          </p>

          <div className="mt-4 flex flex-wrap items-center gap-2 text-[11px]">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-[#fbfaff] px-2.5 py-1 font-medium text-ink-600">
              <CalendarRange
                size={13}
                className="text-brand-500"
              />
              数据时间范围：{dateRange}
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 font-semibold text-amber-700">
              <History size={13} />
              历史数据集 · 不代表当前实时市场
            </span>
            <span className="text-ink-400">
              数据生成于 {formatDateTime(generatedAt)}
            </span>
          </div>
        </div>

        <button
          type="button"
          disabled={isRefreshing}
          className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
          onClick={onRefresh}
        >
          <RefreshCw
            size={15}
            className={
              isRefreshing ? 'animate-spin' : ''
            }
          />
          {isRefreshing ? '刷新中…' : '刷新数据'}
        </button>
      </div>
    </div>
  )
}
