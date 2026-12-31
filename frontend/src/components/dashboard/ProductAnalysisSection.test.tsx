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
import { ProductAnalysisSection } from './ProductAnalysisSection'

afterEach(cleanup)

describe('ProductAnalysisSection', () => {
  it('展示产品名称、品牌、评论量和评分榜门槛', () => {
    const products =
      makeDashboardResponse().data.products
    const onMinReviewsChange = vi.fn()

    render(
      <ProductAnalysisSection
        products={products}
        isRefreshing={false}
        onMinReviewsChange={onMinReviewsChange}
      />,
    )

    expect(
      screen.getByText(
        'Lip Sleeping Mask Intense Hydration with Vitamin C',
      ),
    ).toBeTruthy()
    expect(screen.getByText(/LANEIGE/)).toBeTruthy()
    expect(
      screen.getByLabelText('产品评分榜最低评论数'),
    ).toBeTruthy()
    expect(
      screen.getByText('评分榜最低评论数'),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', {
        name: '评分最高 Top 10',
      }),
    )
    expect(
      screen.getByText(
        'Youth Reformer Firming Vitamin C Oil Serum',
      ),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', {
        name: '评分最低 Top 10',
      }),
    )
    expect(
      screen.getByText('Clean Lip Balm & Scrub'),
    ).toBeTruthy()

    fireEvent.change(
      screen.getByLabelText(
        '产品评分榜最低评论数',
      ),
      { target: { value: '100' } },
    )
    expect(onMinReviewsChange).toHaveBeenCalledWith(100)
  })
})
