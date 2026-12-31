import {
  describe,
  expect,
  it,
} from 'vitest'
import { makeDashboardResponse } from '../../test/dashboardFixture'
import {
  buildPrimaryCategoryOption,
  buildRecommendationOption,
  buildReviewRatingOption,
  buildSecondaryCategoryOption,
} from './chartOptions'

interface TestSeries {
  name?: string
  type?: string
  yAxisIndex?: number
  data?: unknown[]
}

interface TestAxis {
  name?: string
  max?: number
  data?: unknown[]
  axisLabel?: {
    formatter?: (
      value: string,
      index: number,
    ) => string
  }
}

describe('dashboard chart options', () => {
  it('评论数量与平均评分使用双 Y 轴并标记不完整周期', () => {
    const trends =
      makeDashboardResponse().data.trends
    const option = buildReviewRatingOption(trends)
    const series = option.series as unknown as TestSeries[]
    const yAxis = option.yAxis as unknown as TestAxis[]
    const xAxis = option.xAxis as unknown as TestAxis

    expect(series.map((item) => item.name)).toEqual([
      '评论数量',
      '平均评分',
    ])
    expect(series[0].yAxisIndex).toBe(0)
    expect(series[1].yAxisIndex).toBe(1)
    expect(yAxis[1].max).toBe(5)
    expect(
      xAxis.axisLabel?.formatter?.('2008', 0),
    ).toBe('2008*')
    expect(
      xAxis.axisLabel?.formatter?.('2022', 1),
    ).toBe('2022')
  })

  it('推荐率图使用百分比轴并包含覆盖率序列', () => {
    const trends =
      makeDashboardResponse().data.trends
    const option = buildRecommendationOption(trends)
    const series = option.series as unknown as TestSeries[]
    const yAxis = option.yAxis as unknown as TestAxis

    expect(series.map((item) => item.name)).toEqual([
      '推荐率',
      '推荐数据覆盖率',
    ])
    expect(yAxis.max).toBe(100)
    expect(series[0].data).toEqual([
      null,
      85.72,
      83.98,
    ])
  })

  it('品类图使用真实的 product_count 和 review_count', () => {
    const categories =
      makeDashboardResponse().data.categories
    const primary = buildPrimaryCategoryOption(
      categories.product_mix,
    )
    const secondary = buildSecondaryCategoryOption(
      categories.review_distribution,
    )
    const primarySeries =
      primary.series as unknown as TestSeries[]
    const secondarySeries =
      secondary.series as unknown as TestSeries[]

    expect(primarySeries[0].data).toEqual([
      2420,
      2369,
    ])
    expect(secondarySeries[0].data).toEqual([
      222042,
      297399,
    ])
  })
})
