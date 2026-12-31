import type { DashboardResponse } from '../types/api'

export function makeDashboardResponse(): DashboardResponse {
  return {
    success: true,
    generated_at: '2026-12-30T15:26:11.244133Z',
    data: {
      overview: {
        brand_count: 304,
        product_count: 8494,
        review_count: 1094411,
        average_rating: 4.2992,
        review_date_min: '2008-08-28',
        review_date_max: '2023-03-21',
        reviewed_product_count: 2351,
        unreviewed_product_count: 6143,
      },
      brands: {
        review_limit: 10,
        rating_min_reviews: 1000,
        top_by_reviews: [
          {
            brand_id: 1254,
            brand_name: 'CLINIQUE',
            product_count: 179,
            review_count: 49029,
            avg_rating: 4.2498,
          },
          {
            brand_id: 6041,
            brand_name: 'Tatcha',
            product_count: 52,
            review_count: 46770,
            avg_rating: 4.24,
          },
        ],
        top_by_rating: [
          {
            brand_id: 6349,
            brand_name: 'DAMDAM',
            product_count: 8,
            review_count: 1128,
            avg_rating: 4.7393,
          },
          {
            brand_id: 1,
            brand_name: 'Dr. Lara Devgan Scientific Beauty',
            product_count: 10,
            review_count: 1421,
            avg_rating: 4.7164,
          },
        ],
        bottom_by_rating: [
          {
            brand_id: 6355,
            brand_name: 'Topicals',
            product_count: 6,
            review_count: 1838,
            avg_rating: 3.6605,
          },
        ],
      },
      products: {
        review_limit: 10,
        rating_min_reviews: 50,
        top_by_reviews: [
          {
            product_id: 'P420652',
            product_name:
              'Lip Sleeping Mask Intense Hydration with Vitamin C',
            brand_name: 'LANEIGE',
            primary_category: 'Skincare',
            price_usd: 24.0,
            review_count: 16138,
            avg_rating: 4.3505,
          },
          {
            product_id: 'P7880',
            product_name:
              'Soy Hydrating Gentle Face Cleanser',
            brand_name: 'fresh',
            primary_category: 'Skincare',
            price_usd: 39.0,
            review_count: 8736,
            avg_rating: 4.3626,
          },
        ],
        top_by_rating: [
          {
            product_id: 'P476676',
            product_name:
              'Youth Reformer Firming Vitamin C Oil Serum',
            brand_name: 'FaceGym',
            primary_category: 'Skincare',
            price_usd: 110.0,
            review_count: 53,
            avg_rating: 4.9623,
          },
        ],
        bottom_by_rating: [
          {
            product_id: 'P460855',
            product_name: 'Clean Lip Balm & Scrub',
            brand_name: 'SEPHORA COLLECTION',
            primary_category: 'Skincare',
            price_usd: 7.0,
            review_count: 611,
            avg_rating: 2.2799,
          },
        ],
      },
      trends: {
        granularity: 'year',
        partial_periods: ['2008', '2023'],
        items: [
          {
            period_start: '2008-01-01',
            review_count: 2761,
            avg_rating: 4.4531,
            recommended_count: 0,
            not_recommended_count: 0,
            recommendation_response_count: 0,
            recommendation_rate_pct: null,
            recommendation_coverage_pct: 0.0,
            is_partial: true,
          },
          {
            period_start: '2022-01-01',
            review_count: 192227,
            avg_rating: 4.3384,
            recommended_count: 164784,
            not_recommended_count: 27443,
            recommendation_response_count: 192227,
            recommendation_rate_pct: 85.72,
            recommendation_coverage_pct: 100.0,
            is_partial: false,
          },
          {
            period_start: '2023-01-01',
            review_count: 49531,
            avg_rating: 4.2898,
            recommended_count: 41559,
            not_recommended_count: 7930,
            recommendation_response_count: 49489,
            recommendation_rate_pct: 83.98,
            recommendation_coverage_pct: 99.92,
            is_partial: true,
          },
        ],
      },
      categories: {
        product_mix: [
          {
            primary_category: 'Skincare',
            product_count: 2420,
            review_count: 1094411,
            avg_rating: 4.2992,
          },
          {
            primary_category: 'Makeup',
            product_count: 2369,
            review_count: 0,
            avg_rating: null,
          },
        ],
        review_distribution: [
          {
            secondary_category: 'Moisturizers',
            product_count: 551,
            reviewed_product_count: 538,
            review_count: 297399,
            avg_rating: 4.3173,
          },
          {
            secondary_category: 'Treatments',
            product_count: 466,
            reviewed_product_count: 452,
            review_count: 222042,
            avg_rating: 4.3043,
          },
        ],
        note: '当前数据中评论仅覆盖 Skincare 主品类产品；评论分布使用 secondary_category 展示。',
      },
    },
  }
}
