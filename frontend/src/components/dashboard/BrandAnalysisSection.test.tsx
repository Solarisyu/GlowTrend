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
import { BrandAnalysisSection } from './BrandAnalysisSection'

afterEach(cleanup)

describe('BrandAnalysisSection', () => {
  it('展示评论量榜、评分榜和最低评论门槛', () => {
    const brands =
      makeDashboardResponse().data.brands
    const onMinReviewsChange = vi.fn()

    render(
      <BrandAnalysisSection
        brands={brands}
        isRefreshing={false}
        onMinReviewsChange={onMinReviewsChange}
      />,
    )

    expect(screen.getByText('CLINIQUE')).toBeTruthy()
    expect(screen.getByText('Tatcha')).toBeTruthy()
    expect(
      screen.getByText('评分榜最低评论数'),
    ).toBeTruthy()

    const thresholdSelect = screen.getByLabelText(
      '品牌评分榜最低评论数',
    ) as HTMLSelectElement

    expect(thresholdSelect.value).toBe('1000')

    fireEvent.click(
      screen.getByRole('button', {
        name: '评分最高 Top 10',
      }),
    )
    expect(screen.getByText('DAMDAM')).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', {
        name: '评分最低 Top 10',
      }),
    )
    expect(screen.getByText('Topicals')).toBeTruthy()

    fireEvent.change(thresholdSelect, {
      target: { value: '500' },
    })
    expect(onMinReviewsChange).toHaveBeenCalledWith(500)
  })
})
