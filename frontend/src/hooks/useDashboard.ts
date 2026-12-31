import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react'
import {
  ApiError,
  getDashboard,
} from '../services/api'
import type {
  DashboardQueryParams,
  DashboardResponse,
} from '../types/api'

interface DashboardState {
  data: DashboardResponse | null
  isLoading: boolean
  isRefreshing: boolean
  error: string | null
  lastUpdated: Date | null
}

export interface UseDashboardResult {
  data: DashboardResponse | null
  isLoading: boolean
  isRefreshing: boolean
  error: string | null
  lastUpdated: Date | null
  refresh: () => void
  retry: () => void
}

const INITIAL_STATE: DashboardState = {
  data: null,
  isLoading: true,
  isRefreshing: false,
  error: null,
  lastUpdated: null,
}

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message
  }

  return 'Dashboard 数据加载失败，请稍后重试。'
}

export function useDashboard(
  params: DashboardQueryParams = {},
): UseDashboardResult {
  const {
    brand_limit,
    brand_min_reviews,
    product_limit,
    product_min_reviews,
    trend_granularity,
    category_limit,
  } = params

  const [state, setState] =
    useState<DashboardState>(INITIAL_STATE)
  const [refreshToken, setRefreshToken] = useState(0)
  const requestSequence = useRef(0)

  useEffect(() => {
    const controller = new AbortController()
    const requestId = ++requestSequence.current

    setState((previous) => ({
      ...previous,
      isLoading: previous.data === null,
      isRefreshing: previous.data !== null,
      error: null,
    }))

    getDashboard(
      {
        brand_limit,
        brand_min_reviews,
        product_limit,
        product_min_reviews,
        trend_granularity,
        category_limit,
      },
      controller.signal,
    )
      .then((data) => {
        if (requestId !== requestSequence.current) {
          return
        }

        setState({
          data,
          isLoading: false,
          isRefreshing: false,
          error: null,
          lastUpdated: new Date(),
        })
      })
      .catch((error: unknown) => {
        if (
          controller.signal.aborted ||
          (error instanceof ApiError &&
            error.code === 'aborted')
        ) {
          return
        }

        if (requestId !== requestSequence.current) {
          return
        }

        setState((previous) => ({
          ...previous,
          isLoading: false,
          isRefreshing: false,
          error: getErrorMessage(error),
        }))
      })

    return () => controller.abort()
  }, [
    brand_limit,
    brand_min_reviews,
    product_limit,
    product_min_reviews,
    trend_granularity,
    category_limit,
    refreshToken,
  ])

  const refresh = useCallback(() => {
    setRefreshToken((value) => value + 1)
  }, [])

  const retry = refresh

  return {
    ...state,
    refresh,
    retry,
  }
}
