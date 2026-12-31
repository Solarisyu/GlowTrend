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
import type { UseDashboardResult } from '../../hooks/useDashboard'
import { useDashboard } from '../../hooks/useDashboard'
import { DashboardView } from './DashboardView'

vi.mock('../../hooks/useDashboard', () => ({
  useDashboard: vi.fn(),
}))

const mockedUseDashboard = vi.mocked(useDashboard)

function result(
  overrides: Partial<UseDashboardResult> = {},
): UseDashboardResult {
  return {
    data: null,
    isLoading: false,
    isRefreshing: false,
    error: null,
    lastUpdated: null,
    refresh: vi.fn(),
    retry: vi.fn(),
    ...overrides,
  }
}

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('DashboardView', () => {
  it('首次加载时展示 Skeleton 并传入默认查询参数', () => {
    mockedUseDashboard.mockReturnValue(
      result({ isLoading: true }),
    )

    render(<DashboardView />)

    expect(
      screen.getByLabelText(
        '正在加载 Dashboard 数据',
      ),
    ).toBeTruthy()
    expect(mockedUseDashboard).toHaveBeenCalledWith({
      brand_limit: 10,
      brand_min_reviews: 1000,
      product_limit: 10,
      product_min_reviews: 50,
      trend_granularity: 'year',
      category_limit: 50,
    })
  })

  it('首次加载失败时展示错误状态并支持重试', () => {
    const retry = vi.fn()

    mockedUseDashboard.mockReturnValue(
      result({
        error: '服务暂时不可用',
        retry,
      }),
    )

    render(<DashboardView />)

    expect(screen.getByRole('alert')).toBeTruthy()
    expect(
      screen.getByText('服务暂时不可用'),
    ).toBeTruthy()

    fireEvent.click(
      screen.getByRole('button', { name: /重试/ }),
    )

    expect(retry).toHaveBeenCalledTimes(1)
  })
})
