import type {
  DashboardTrends,
  PrimaryCategoryItem,
  SecondaryCategoryItem,
} from '../../types/api'
import type { EChartsOption } from '../../utils/echarts'
import {
  formatCompactNumber,
  formatTrendPeriod,
} from '../../utils/dashboard'

const BRAND_COLOR = '#8b5cf6'
const BRAND_DARK = '#6d28d9'
const PARTIAL_COLOR = '#f59e0b'
const MUTED_COLOR = '#9a8fa7'
const AXIS_COLOR = '#776b86'
const GRID_LINE_COLOR = '#f0edf6'
const AXIS_LINE_COLOR = '#e9e5f1'

function trendAxisLabel(
  partialFlags: boolean[],
) {
  return (value: string, index: number) =>
    partialFlags[index] ? `${value}*` : value
}

export function buildReviewRatingOption(
  trends: DashboardTrends,
): EChartsOption {
  const categories = trends.items.map((item) =>
    formatTrendPeriod(
      item.period_start,
      trends.granularity,
    ),
  )
  const partialFlags = trends.items.map(
    (item) => item.is_partial,
  )

  return {
    animationDuration: 300,
    legend: {
      top: 0,
      right: 0,
      itemWidth: 12,
      itemHeight: 8,
      textStyle: {
        color: AXIS_COLOR,
        fontSize: 11,
      },
    },
    grid: {
      top: 42,
      left: 16,
      right: 16,
      bottom: 36,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    xAxis: {
      type: 'category',
      data: categories,
      axisLine: {
        lineStyle: { color: AXIS_LINE_COLOR },
      },
      axisTick: { show: false },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        hideOverlap: true,
        formatter: trendAxisLabel(partialFlags),
      },
    },
    yAxis: [
      {
        type: 'value',
        name: '评论数量',
        nameTextStyle: {
          color: AXIS_COLOR,
          fontSize: 11,
        },
        axisLabel: {
          color: AXIS_COLOR,
          fontSize: 11,
          formatter: (value: number) =>
            formatCompactNumber(value),
        },
        splitLine: {
          lineStyle: { color: GRID_LINE_COLOR },
        },
      },
      {
        type: 'value',
        name: '平均评分',
        min: 1,
        max: 5,
        nameTextStyle: {
          color: AXIS_COLOR,
          fontSize: 11,
        },
        axisLabel: {
          color: AXIS_COLOR,
          fontSize: 11,
        },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: '评论数量',
        type: 'bar',
        yAxisIndex: 0,
        barMaxWidth: 28,
        data: trends.items.map((item) => ({
          value: item.review_count,
          itemStyle: {
            color: item.is_partial
              ? PARTIAL_COLOR
              : BRAND_COLOR,
            borderRadius: [4, 4, 0, 0],
          },
        })),
      },
      {
        name: '平均评分',
        type: 'line',
        yAxisIndex: 1,
        data: trends.items.map(
          (item) => item.avg_rating,
        ),
        connectNulls: false,
        symbolSize: 5,
        lineStyle: {
          color: BRAND_DARK,
          width: 2,
        },
        itemStyle: { color: BRAND_DARK },
      },
    ],
  }
}

export function buildRecommendationOption(
  trends: DashboardTrends,
): EChartsOption {
  const categories = trends.items.map((item) =>
    formatTrendPeriod(
      item.period_start,
      trends.granularity,
    ),
  )
  const partialFlags = trends.items.map(
    (item) => item.is_partial,
  )

  return {
    animationDuration: 300,
    legend: {
      top: 0,
      right: 0,
      itemWidth: 12,
      itemHeight: 8,
      textStyle: {
        color: AXIS_COLOR,
        fontSize: 11,
      },
    },
    grid: {
      top: 42,
      left: 16,
      right: 16,
      bottom: 36,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
    },
    xAxis: {
      type: 'category',
      data: categories,
      axisLine: {
        lineStyle: { color: AXIS_LINE_COLOR },
      },
      axisTick: { show: false },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        hideOverlap: true,
        formatter: trendAxisLabel(partialFlags),
      },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      name: '百分比 (%)',
      nameTextStyle: {
        color: AXIS_COLOR,
        fontSize: 11,
      },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        formatter: '{value}%',
      },
      splitLine: {
        lineStyle: { color: GRID_LINE_COLOR },
      },
    },
    series: [
      {
        name: '推荐率',
        type: 'line',
        data: trends.items.map(
          (item) => item.recommendation_rate_pct,
        ),
        connectNulls: false,
        symbolSize: 5,
        lineStyle: {
          color: BRAND_COLOR,
          width: 2,
        },
        itemStyle: { color: BRAND_COLOR },
      },
      {
        name: '推荐数据覆盖率',
        type: 'line',
        data: trends.items.map(
          (item) =>
            item.recommendation_coverage_pct,
        ),
        connectNulls: false,
        symbolSize: 4,
        lineStyle: {
          color: MUTED_COLOR,
          width: 1.5,
          type: 'dashed',
        },
        itemStyle: { color: MUTED_COLOR },
      },
    ],
  }
}

export function buildPrimaryCategoryOption(
  productMix: PrimaryCategoryItem[],
): EChartsOption {
  return {
    animationDuration: 300,
    grid: {
      top: 24,
      left: 16,
      right: 16,
      bottom: 48,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    xAxis: {
      type: 'category',
      data: productMix.map(
        (item) => item.primary_category,
      ),
      axisLine: {
        lineStyle: { color: AXIS_LINE_COLOR },
      },
      axisTick: { show: false },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        interval: 0,
        rotate: 24,
        hideOverlap: true,
      },
    },
    yAxis: {
      type: 'value',
      name: '产品数量',
      nameTextStyle: {
        color: AXIS_COLOR,
        fontSize: 11,
      },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        formatter: (value: number) =>
          formatCompactNumber(value),
      },
      splitLine: {
        lineStyle: { color: GRID_LINE_COLOR },
      },
    },
    series: [
      {
        name: '产品数量',
        type: 'bar',
        data: productMix.map(
          (item) => item.product_count,
        ),
        barMaxWidth: 34,
        itemStyle: {
          color: BRAND_COLOR,
          borderRadius: [5, 5, 0, 0],
        },
        emphasis: {
          itemStyle: { color: BRAND_DARK },
        },
      },
    ],
  }
}

export function buildSecondaryCategoryOption(
  reviewDistribution: SecondaryCategoryItem[],
): EChartsOption {
  const ordered = [...reviewDistribution].reverse()

  return {
    animationDuration: 300,
    grid: {
      top: 24,
      left: 16,
      right: 24,
      bottom: 42,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    xAxis: {
      type: 'value',
      name: '评论数量',
      nameLocation: 'middle',
      nameGap: 26,
      nameTextStyle: {
        color: AXIS_COLOR,
        fontSize: 11,
      },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        formatter: (value: number) =>
          formatCompactNumber(value),
      },
      splitLine: {
        lineStyle: { color: GRID_LINE_COLOR },
      },
    },
    yAxis: {
      type: 'category',
      data: ordered.map(
        (item) => item.secondary_category,
      ),
      axisLine: {
        lineStyle: { color: AXIS_LINE_COLOR },
      },
      axisTick: { show: false },
      axisLabel: {
        color: AXIS_COLOR,
        fontSize: 11,
        width: 130,
        overflow: 'truncate',
      },
    },
    series: [
      {
        name: '评论数量',
        type: 'bar',
        data: ordered.map(
          (item) => item.review_count,
        ),
        barMaxWidth: 18,
        itemStyle: {
          color: BRAND_COLOR,
          borderRadius: [0, 4, 4, 0],
        },
        emphasis: {
          itemStyle: { color: BRAND_DARK },
        },
      },
    ],
  }
}
