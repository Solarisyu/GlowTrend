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
  render,
  screen,
} from '@testing-library/react'
import { makeDashboardResponse } from '../../test/dashboardFixture'
import { CategoryAnalysisSection } from './CategoryAnalysisSection'

vi.mock('./CategoryCharts', () => ({
  CategoryCharts: () => (
    <div>category-chart-mock</div>
  ),
}))

afterEach(cleanup)

describe('CategoryAnalysisSection', () => {
  it('展示 API 说明、二级品类分布和关键指标', async () => {
    const categories =
      makeDashboardResponse().data.categories

    render(
      <CategoryAnalysisSection
        categories={categories}
      />,
    )

    expect(
      screen.getByText(
        '当前数据中评论仅覆盖 Skincare 主品类产品；评论分布使用 secondary_category 展示。',
      ),
    ).toBeTruthy()
    expect(
      await screen.findByText('category-chart-mock'),
    ).toBeTruthy()
    expect(
      screen.getByRole('table', {
        name: '二级品类评论分布明细',
      }),
    ).toBeTruthy()
    expect(
      screen.getByText('Moisturizers'),
    ).toBeTruthy()
    expect(screen.getByText('297,399')).toBeTruthy()
    expect(screen.getByText('4.3173')).toBeTruthy()
    expect(screen.getByText('主品类 2 个')).toBeTruthy()
  })
})
