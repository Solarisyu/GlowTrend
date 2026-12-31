import { useMemo, useState } from 'react'
import { ShieldCheck } from 'lucide-react'
import type {
  BrandRankingItem,
  DashboardBrands,
} from '../../types/api'
import { formatNumber } from '../../utils/format'
import { formatRating } from '../../utils/dashboard'
import {
  RankingTable,
  type RankingColumn,
} from './RankingTable'
import { SegmentedControl } from './SegmentedControl'

type BrandTab = 'reviews' | 'top' | 'bottom'

const BRAND_COLUMNS: RankingColumn<BrandRankingItem>[] = [
  {
    key: 'brand',
    header: '品牌',
    render: (item) => (
      <span className="font-medium text-ink-900">
        {item.brand_name}
      </span>
    ),
  },
  {
    key: 'products',
    header: '产品数',
    align: 'right',
    render: (item) => formatNumber(item.product_count),
  },
  {
    key: 'reviews',
    header: '评论数',
    align: 'right',
    render: (item) => formatNumber(item.review_count),
  },
  {
    key: 'rating',
    header: '平均评分',
    align: 'right',
    render: (item) => (
      <span className="font-semibold text-ink-800">
        {formatRating(item.avg_rating)}
      </span>
    ),
  },
]

interface BrandAnalysisSectionProps {
  brands: DashboardBrands
  isRefreshing: boolean
  onMinReviewsChange: (value: number) => void
}

export function BrandAnalysisSection({
  brands,
  isRefreshing,
  onMinReviewsChange,
}: BrandAnalysisSectionProps) {
  const [activeTab, setActiveTab] =
    useState<BrandTab>('reviews')

  const thresholdOptions = useMemo(
    () =>
      Array.from(
        new Set([
          100,
          500,
          1000,
          2000,
          5000,
          brands.rating_min_reviews,
        ]),
      ).sort((left, right) => left - right),
    [brands.rating_min_reviews],
  )

  const tabs: Array<{
    value: BrandTab
    label: string
  }> = [
    {
      value: 'reviews',
      label: `评论量 Top ${brands.review_limit}`,
    },
    {
      value: 'top',
      label: `评分最高 Top ${brands.review_limit}`,
    },
    {
      value: 'bottom',
      label: `评分最低 Top ${brands.review_limit}`,
    },
  ]

  const items =
    activeTab === 'reviews'
      ? brands.top_by_reviews
      : activeTab === 'top'
        ? brands.top_by_rating
        : brands.bottom_by_rating

  const activeLabel =
    tabs.find((tab) => tab.value === activeTab)?.label ??
    '品牌榜单'

  return (
    <section className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Brands
          </p>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
            品牌分析
          </h2>
          <p className="mt-1.5 max-w-2xl text-xs leading-6 text-ink-500">
            查看品牌评论量排名与评分排名。品牌产品数包含没有评论的产品；
            评分榜仅纳入评论数达到门槛的品牌。
          </p>
        </div>

        <label className="flex shrink-0 flex-wrap items-center gap-2 text-xs text-ink-500">
          <span className="inline-flex items-center gap-1.5 font-medium">
            <ShieldCheck
              size={14}
              className="text-brand-500"
            />
            评分榜最低评论数
          </span>
          <select
            aria-label="品牌评分榜最低评论数"
            value={brands.rating_min_reviews}
            disabled={isRefreshing}
            className="rounded-xl border border-line bg-white px-3 py-2 text-xs font-semibold text-ink-700 outline-none transition focus:border-brand-300 focus:ring-2 focus:ring-brand-100 disabled:cursor-not-allowed disabled:opacity-60"
            onChange={(event) =>
              onMinReviewsChange(
                Number(event.target.value),
              )
            }
          >
            {thresholdOptions.map((value) => (
              <option key={value} value={value}>
                ≥ {formatNumber(value)} 条
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <SegmentedControl
          options={tabs}
          value={activeTab}
          onChange={setActiveTab}
          ariaLabel="品牌分析榜单"
        />
        <span className="rounded-full border border-line bg-[#fbfaff] px-2.5 py-1 text-[11px] text-ink-400">
          评分榜门槛：≥{' '}
          {formatNumber(brands.rating_min_reviews)} 条评论
        </span>
      </div>

      <div className="mt-4">
        <RankingTable
          items={items}
          columns={BRAND_COLUMNS}
          rowKey={(item) => String(item.brand_id)}
          ariaLabel={`${activeLabel} 品牌榜单`}
          emptyLabel={
            activeTab === 'reviews'
              ? '暂无品牌评论量数据'
              : '当前门槛下暂无品牌评分数据'
          }
        />
      </div>
    </section>
  )
}
