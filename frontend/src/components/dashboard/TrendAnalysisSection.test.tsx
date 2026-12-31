// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'
import {
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react'
import { makeDashboardResponse } from '../../test/dashboardFixture'
import { TrendAnalysisSection } from './TrendAnalysisSection'

vi.mock('./TrendCharts', () => ({
  TrendCharts: () => (
    <div>trend-chart-mock</div>
  ),
}))

afterEach(cleanup)

describe('TrendAnalysisSection', () => {
  it('展示不完整周期、粒度切换和趋势说明', async () => {
    const trends =
      makeDashboardResponse().data.trends
    const onGranularityChange = vi.fn()

    render(
      <TrendAnalysisSection
        trends={trends}
        granularity="year"
        isRefreshing={false}
        onGranularityChange={onGranularityChange}
      />,
    )

    expect(
      screen.getByRole('heading', {
        name: '时间趋势',
      }),
    ).toBeTruthy()
    expect(
      screen.getByText(/不完整周期：2008、2023/),
    ).toBeTruthy()
    expect(
      screen.getByText(/带 \* 的周期为不完整周期/),
    ).toBeTruthy()
    expect(
      await screen.findByText('trend-chart-mock'),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', { name: '月度' }),
    )
    expect(onGranularityChange).toHaveBeenCalledWith(
      'month',
    )
  })
})
