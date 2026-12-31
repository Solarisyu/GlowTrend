import { useMemo, useState } from 'react'
import { ShieldCheck } from 'lucide-react'
import type {
  DashboardProducts,
  ProductRankingItem,
} from '../../types/api'
import { formatNumber } from '../../utils/format'
import { formatRating } from '../../utils/dashboard'
import {
  RankingTable,
  type RankingColumn,
} from './RankingTable'
import { SegmentedControl } from './SegmentedControl'

type ProductTab = 'reviews' | 'top' | 'bottom'

const PRODUCT_COLUMNS: RankingColumn<ProductRankingItem>[] = [
  {
    key: 'product',
    header: '产品',
    render: (item) => (
      <div className="min-w-[220px] max-w-[380px]">
        <p
          className="line-clamp-2 text-sm font-medium text-ink-900"
          title={item.product_name}
        >
          {item.product_name}
        </p>
        <p className="mt-1 text-[11px] text-ink-400">
          {item.brand_name ?? '—'}
          {' · '}
          {item.primary_category}
        </p>
      </div>
    ),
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

interface ProductAnalysisSectionProps {
  products: DashboardProducts
  isRefreshing: boolean
  onMinReviewsChange: (value: number) => void
}

export function ProductAnalysisSection({
  products,
  isRefreshing,
  onMinReviewsChange,
}: ProductAnalysisSectionProps) {
  const [activeTab, setActiveTab] =
    useState<ProductTab>('reviews')

  const thresholdOptions = useMemo(
    () =>
      Array.from(
        new Set([
          10,
          50,
          100,
          500,
          1000,
          products.rating_min_reviews,
        ]),
      ).sort((left, right) => left - right),
    [products.rating_min_reviews],
  )

  const tabs: Array<{
    value: ProductTab
    label: string
  }> = [
    {
      value: 'reviews',
      label: `评论量 Top ${products.review_limit}`,
    },
    {
      value: 'top',
      label: `评分最高 Top ${products.review_limit}`,
    },
    {
      value: 'bottom',
      label: `评分最低 Top ${products.review_limit}`,
    },
  ]

  const items =
    activeTab === 'reviews'
      ? products.top_by_reviews
      : activeTab === 'top'
        ? products.top_by_rating
        : products.bottom_by_rating

  const activeLabel =
    tabs.find((tab) => tab.value === activeTab)?.label ??
    '产品榜单'

  return (
    <section className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Products
          </p>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
            产品分析
          </h2>
          <p className="mt-1.5 max-w-2xl text-xs leading-6 text-ink-500">
            查看产品评论量与平均评分。产品名称较长时会在单元格内截断，
            可通过悬浮标题查看完整名称。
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
            aria-label="产品评分榜最低评论数"
            value={products.rating_min_reviews}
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
          ariaLabel="产品分析榜单"
        />
        <span className="rounded-full border border-line bg-[#fbfaff] px-2.5 py-1 text-[11px] text-ink-400">
          评分榜门槛：≥{' '}
          {formatNumber(products.rating_min_reviews)} 条评论
        </span>
      </div>

      <div className="mt-4">
        <RankingTable
          items={items}
          columns={PRODUCT_COLUMNS}
          rowKey={(item) => item.product_id}
          ariaLabel={`${activeLabel} 产品榜单`}
          emptyLabel={
            activeTab === 'reviews'
              ? '暂无产品评论量数据'
              : '当前门槛下暂无产品评分数据'
          }
        />
      </div>
    </section>
  )
}
