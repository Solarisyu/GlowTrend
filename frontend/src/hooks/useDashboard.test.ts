// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'
import {
  act,
  cleanup,
  renderHook,
  waitFor,
} from '@testing-library/react'
import {
  ApiError,
  getDashboard,
} from '../services/api'
import type { DashboardResponse } from '../types/api'
import { makeDashboardResponse } from '../test/dashboardFixture'
import { useDashboard } from './useDashboard'

vi.mock('../services/api', async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import('../services/api')
    >()
  return {
    ...actual,
    getDashboard: vi.fn(),
  }
})

const mockedGetDashboard = vi.mocked(getDashboard)

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('useDashboard', () => {
  it('从 loading 进入成功状态并传递查询参数', async () => {
    mockedGetDashboard.mockResolvedValue(
      makeDashboardResponse(),
    )

    const { result } = renderHook(() =>
      useDashboard({
        brand_limit: 5,
        trend_granularity: 'month',
      }),
    )

    expect(result.current.isLoading).toBe(true)

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })

    expect(result.current.data?.data.overview.brand_count).toBe(
      304,
    )
    expect(result.current.error).toBeNull()
    expect(mockedGetDashboard).toHaveBeenCalledWith(
      expect.objectContaining({
        brand_limit: 5,
        trend_granularity: 'month',
      }),
      expect.any(AbortSignal),
    )
  })

  it('参数变化时重新请求并替换数据', async () => {
    mockedGetDashboard.mockResolvedValueOnce(
      makeDashboardResponse(),
    )

    type Props = {
      params: {
        trend_granularity: 'year' | 'month'
      }
    }

    const { result, rerender } = renderHook(
      ({ params }: Props) => useDashboard(params),
      {
        initialProps: {
          params: {
            trend_granularity: 'year',
          },
        } as Props,
      },
    )

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })

    const monthResponse = makeDashboardResponse()
    monthResponse.data.trends.granularity = 'month'
    mockedGetDashboard.mockResolvedValueOnce(
      monthResponse,
    )

    rerender({
      params: {
        trend_granularity: 'month',
      },
    })

    await waitFor(() => {
      expect(
        result.current.data?.data.trends.granularity,
      ).toBe('month')
    })

    expect(mockedGetDashboard).toHaveBeenCalledTimes(2)
  })

  it('错误后可以通过 retry 重试', async () => {
    mockedGetDashboard
      .mockRejectedValueOnce(
        new ApiError('服务异常', {
          code: 'http',
          status: 500,
        }),
      )
      .mockResolvedValueOnce(makeDashboardResponse())

    const { result } = renderHook(() =>
      useDashboard(),
    )

    await waitFor(() => {
      expect(result.current.error).toBe('服务异常')
    })

    expect(result.current.data).toBeNull()
    expect(result.current.isLoading).toBe(false)

    act(() => {
      result.current.retry()
    })

    await waitFor(() => {
      expect(
        result.current.data?.data.overview.brand_count,
      ).toBe(304)
    })

    expect(result.current.error).toBeNull()
    expect(mockedGetDashboard).toHaveBeenCalledTimes(2)
  })

  it('refresh 时保留已有数据并标记 isRefreshing', async () => {
    mockedGetDashboard.mockResolvedValueOnce(
      makeDashboardResponse(),
    )

    const { result } = renderHook(() =>
      useDashboard(),
    )

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })

    let resolveSecond:
      | ((value: DashboardResponse) => void)
      | undefined

    const secondPromise =
      new Promise<DashboardResponse>((resolve) => {
        resolveSecond = resolve
      })

    mockedGetDashboard.mockReturnValueOnce(secondPromise)

    act(() => {
      result.current.refresh()
    })

    await waitFor(() => {
      expect(result.current.isRefreshing).toBe(true)
    })

    const refreshed = makeDashboardResponse()
    refreshed.data.overview.review_count = 123
    resolveSecond?.(refreshed)

    await waitFor(() => {
      expect(result.current.isRefreshing).toBe(false)
    })

    expect(
      result.current.data?.data.overview.review_count,
    ).toBe(123)
    expect(mockedGetDashboard).toHaveBeenCalledTimes(2)
  })
})
