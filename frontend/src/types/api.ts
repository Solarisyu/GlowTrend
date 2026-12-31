export interface QueryRecord {
  sql: string
  columns: string[]
  row_count: number
  rows: Record<string, unknown>[]
  truncated: boolean
  row_limit: number | null
  validation: Record<string, unknown>
}

export interface ChatResponse {
  success: boolean
  conversation_id: string
  answer: string
  query_records: QueryRecord[]
}

export interface HealthResponse {
  status: string
  service: string
}

export type TrendGranularity = 'year' | 'month'

export interface DashboardOverview {
  brand_count: number
  product_count: number
  review_count: number
  average_rating: number | null
  review_date_min: string | null
  review_date_max: string | null
  reviewed_product_count: number
  unreviewed_product_count: number
}

export interface BrandRankingItem {
  brand_id: number
  brand_name: string
  product_count: number
  review_count: number
  avg_rating: number | null
}

export interface ProductRankingItem {
  product_id: string
  product_name: string
  brand_name: string | null
  primary_category: string
  price_usd: number | null
  review_count: number
  avg_rating: number | null
}

export interface DashboardBrands {
  review_limit: number
  rating_min_reviews: number
  top_by_reviews: BrandRankingItem[]
  top_by_rating: BrandRankingItem[]
  bottom_by_rating: BrandRankingItem[]
}

export interface DashboardProducts {
  review_limit: number
  rating_min_reviews: number
  top_by_reviews: ProductRankingItem[]
  top_by_rating: ProductRankingItem[]
  bottom_by_rating: ProductRankingItem[]
}

export interface DashboardTrendItem {
  period_start: string
  review_count: number
  avg_rating: number | null
  recommended_count: number
  not_recommended_count: number
  recommendation_response_count: number
  recommendation_rate_pct: number | null
  recommendation_coverage_pct: number | null
  is_partial: boolean
}

export interface DashboardTrends {
  granularity: TrendGranularity
  partial_periods: string[]
  items: DashboardTrendItem[]
}

export interface PrimaryCategoryItem {
  primary_category: string
  product_count: number
  review_count: number
  avg_rating: number | null
}

export interface SecondaryCategoryItem {
  secondary_category: string
  product_count: number
  reviewed_product_count: number
  review_count: number
  avg_rating: number | null
}

export interface DashboardCategories {
  product_mix: PrimaryCategoryItem[]
  review_distribution: SecondaryCategoryItem[]
  note: string
}

export interface DashboardData {
  overview: DashboardOverview
  brands: DashboardBrands
  products: DashboardProducts
  trends: DashboardTrends
  categories: DashboardCategories
}

export interface DashboardResponse {
  success: boolean
  generated_at: string
  data: DashboardData
}

export interface DashboardQueryParams {
  brand_limit?: number
  brand_min_reviews?: number
  product_limit?: number
  product_min_reviews?: number
  trend_granularity?: TrendGranularity
  category_limit?: number
}
