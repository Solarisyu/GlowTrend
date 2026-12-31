import { useMemo, useState } from 'react'
import {
  AlertTriangle,
  RefreshCw,
} from 'lucide-react'
import type { TrendGranularity } from '../../types/api'
import { useDashboard } from '../../hooks/useDashboard'
import { BrandAnalysisSection } from './BrandAnalysisSection'
import { CategoryAnalysisSection } from './CategoryAnalysisSection'
import { DashboardErrorState } from './DashboardErrorState'
import { DashboardHeader } from './DashboardHeader'
import { DashboardKpis } from './DashboardKpis'
import { DashboardNotes } from './DashboardNotes'
import { DashboardSkeleton } from './DashboardSkeleton'
import { ProductAnalysisSection } from './ProductAnalysisSection'
import { TrendAnalysisSection } from './TrendAnalysisSection'

export function DashboardView() {
  const [trendGranularity, setTrendGranularity] =
    useState<TrendGranularity>('year')
  const [brandMinReviews, setBrandMinReviews] =
    useState(1000)
  const [productMinReviews, setProductMinReviews] =
    useState(50)

  const params = useMemo(
    () => ({
      brand_limit: 10,
      brand_min_reviews: brandMinReviews,
      product_limit: 10,
      product_min_reviews: productMinReviews,
      trend_granularity: trendGranularity,
      category_limit: 50,
    }),
    [
      brandMinReviews,
      productMinReviews,
      trendGranularity,
    ],
  )

  const {
    data,
    isLoading,
    isRefreshing,
    error,
    refresh,
    retry,
  } = useDashboard(params)

  if (isLoading && !data) {
    return <DashboardSkeleton />
  }

  if (error && !data) {
    return (
      <DashboardErrorState
        message={error}
        onRetry={retry}
      />
    )
  }

  if (!data) {
    return (
      <DashboardErrorState
        message="Dashboard 暂无可用数据。"
        onRetry={retry}
      />
    )
  }

  const { overview, brands, products, trends, categories } =
    data.data

  return (
    <section
      className="space-y-6"
      aria-busy={isRefreshing}
    >
      <DashboardHeader
        overview={overview}
        generatedAt={data.generated_at}
        isRefreshing={isRefreshing}
        onRefresh={refresh}
      />

      {error ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700"
        >
          <span className="flex items-center gap-2">
            <AlertTriangle size={15} />
            刷新失败：{error}
          </span>
          <button
            type="button"
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-2.5 py-1.5 font-semibold text-rose-700 transition hover:bg-rose-100"
            onClick={retry}
          >
            <RefreshCw size={13} />
            重试
          </button>
        </div>
      ) : null}

      <DashboardKpis overview={overview} />

      <BrandAnalysisSection
        brands={brands}
        isRefreshing={isRefreshing}
        onMinReviewsChange={setBrandMinReviews}
      />

      <ProductAnalysisSection
        products={products}
        isRefreshing={isRefreshing}
        onMinReviewsChange={setProductMinReviews}
      />

      <TrendAnalysisSection
        trends={trends}
        granularity={trends.granularity}
        isRefreshing={isRefreshing}
        onGranularityChange={setTrendGranularity}
      />

      <CategoryAnalysisSection categories={categories} />

      <DashboardNotes
        overview={overview}
        brands={brands}
        products={products}
        categories={categories}
      />
    </section>
  )
}
