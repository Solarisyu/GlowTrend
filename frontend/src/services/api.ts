import type {
  ChatResponse,
  DashboardQueryParams,
  DashboardResponse,
  HealthResponse,
  QueryRecord,
} from '../types/api'

const DEFAULT_BASE_URL = 'http://127.0.0.1:8000'
const REQUEST_TIMEOUT_MS = 120_000
const HEALTH_TIMEOUT_MS = 5_000
const DASHBOARD_TIMEOUT_MS = 60_000

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || DEFAULT_BASE_URL
).replace(/\/+$/, '')

export type ApiErrorCode =
  | 'network'
  | 'timeout'
  | 'http'
  | 'parse'
  | 'aborted'

export class ApiError extends Error {
  readonly code: ApiErrorCode
  readonly status?: number
  readonly details?: unknown

  constructor(
    message: string,
    options: {
      code: ApiErrorCode
      status?: number
      details?: unknown
    },
  ) {
    super(message)
    this.name = 'ApiError'
    this.code = options.code
    this.status = options.status
    this.details = options.details
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function extractDetail(payload: unknown): string | null {
  if (!isRecord(payload)) {
    return null
  }

  const detail = payload.detail

  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (!isRecord(item) || typeof item.msg !== 'string') {
          return null
        }

        if (Array.isArray(item.loc)) {
          return `${item.loc.join('.')}: ${item.msg}`
        }

        return item.msg
      })
      .filter((item): item is string => Boolean(item))

    if (messages.length > 0) {
      return messages.join('；')
    }
  }

  return null
}

function buildHttpErrorMessage(
  status: number,
  payload: unknown,
): string {
  const detail = extractDetail(payload)

  if (status === 422) {
    return detail
      ? `请求参数不合法：${detail}`
      : '请求参数不合法，请检查输入。'
  }

  if (status === 404) {
    return '未找到请求的后端接口，请检查 API 地址。'
  }

  if (status >= 500) {
    return detail || '后端服务暂时不可用，请稍后重试。'
  }

  return detail || `请求失败（HTTP ${status}）。`
}

async function request<T>(
  path: string,
  init: RequestInit,
  timeoutMs: number,
  signal?: AbortSignal,
): Promise<T> {
  const controller = new AbortController()
  const abortFromCaller = () => controller.abort()

  if (signal) {
    if (signal.aborted) {
      controller.abort()
    } else {
      signal.addEventListener('abort', abortFromCaller, {
        once: true,
      })
    }
  }

  const timeoutId = setTimeout(
    () => controller.abort(),
    timeoutMs,
  )

  try {
    let response: Response

    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        ...init,
        signal: controller.signal,
      })
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        if (signal?.aborted) {
          throw new ApiError('请求已取消。', {
            code: 'aborted',
          })
        }

        throw new ApiError('请求超时，请稍后重试。', {
          code: 'timeout',
        })
      }

      throw new ApiError(
        '无法连接后端服务，请确认 FastAPI 已启动并检查 API 地址。',
        { code: 'network' },
      )
    }

    const rawText = await response.text()
    let payload: unknown = null

    if (rawText) {
      try {
        payload = JSON.parse(rawText)
      } catch {
        payload = null
      }
    }

    if (!response.ok) {
      throw new ApiError(
        buildHttpErrorMessage(response.status, payload),
        {
          code: 'http',
          status: response.status,
          details: payload,
        },
      )
    }

    if (payload === null || payload === undefined) {
      throw new ApiError('后端返回了空响应。', {
        code: 'parse',
      })
    }

    return payload as T
  } finally {
    clearTimeout(timeoutId)
    signal?.removeEventListener('abort', abortFromCaller)
  }
}

function normalizeQueryRecords(value: unknown): QueryRecord[] {
  if (!Array.isArray(value)) {
    return []
  }

  return value
    .filter(isRecord)
    .map((item) => {
      const rows = Array.isArray(item.rows)
        ? item.rows.filter(isRecord)
        : []

      return {
        sql: typeof item.sql === 'string' ? item.sql : '',
        columns: Array.isArray(item.columns)
          ? item.columns.map((column) => String(column))
          : [],
        row_count:
          typeof item.row_count === 'number' &&
          Number.isFinite(item.row_count)
            ? item.row_count
            : rows.length,
        rows,
        truncated: Boolean(item.truncated),
        row_limit:
          typeof item.row_limit === 'number'
            ? item.row_limit
            : null,
        validation: isRecord(item.validation)
          ? item.validation
          : {},
      }
    })
    .filter((record) => record.sql.length > 0)
}

export async function checkHealth(): Promise<HealthResponse> {
  const data = await request<HealthResponse>(
    '/health',
    {
      method: 'GET',
      headers: { Accept: 'application/json' },
    },
    HEALTH_TIMEOUT_MS,
  )

  if (
    !isRecord(data) ||
    typeof data.status !== 'string' ||
    typeof data.service !== 'string'
  ) {
    throw new ApiError('后端健康检查响应格式异常。', {
      code: 'parse',
    })
  }

  return {
    status: data.status,
    service: data.service,
  }
}

export async function sendChatMessage(
  message: string,
  conversationId?: string,
): Promise<ChatResponse> {
  const body: {
    message: string
    conversation_id?: string
  } = { message }

  if (conversationId) {
    body.conversation_id = conversationId
  }

  const data = await request<ChatResponse>(
    '/api/chat',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(body),
    },
    REQUEST_TIMEOUT_MS,
  )

  if (
    !isRecord(data) ||
    typeof data.conversation_id !== 'string' ||
    typeof data.answer !== 'string'
  ) {
    throw new ApiError('后端响应格式异常。', {
      code: 'parse',
    })
  }

  return {
    success: Boolean(data.success),
    conversation_id: data.conversation_id,
    answer: data.answer,
    query_records: normalizeQueryRecords(
      data.query_records,
    ),
  }
}

export async function getDashboard(
  params: DashboardQueryParams = {},
  signal?: AbortSignal,
): Promise<DashboardResponse> {
  const search = new URLSearchParams()

  const appendNumber = (
    key: string,
    value: number | undefined,
  ) => {
    if (value !== undefined) {
      search.set(key, String(value))
    }
  }

  appendNumber('brand_limit', params.brand_limit)
  appendNumber(
    'brand_min_reviews',
    params.brand_min_reviews,
  )
  appendNumber('product_limit', params.product_limit)
  appendNumber(
    'product_min_reviews',
    params.product_min_reviews,
  )

  if (params.trend_granularity) {
    search.set(
      'trend_granularity',
      params.trend_granularity,
    )
  }

  appendNumber('category_limit', params.category_limit)

  const queryString = search.toString()
  const path = queryString
    ? `/api/dashboard?${queryString}`
    : '/api/dashboard'

  const data = await request<DashboardResponse>(
    path,
    {
      method: 'GET',
      headers: { Accept: 'application/json' },
    },
    DASHBOARD_TIMEOUT_MS,
    signal,
  )

  if (
    !isRecord(data) ||
    typeof data.success !== 'boolean' ||
    typeof data.generated_at !== 'string' ||
    !isRecord(data.data)
  ) {
    throw new ApiError('Dashboard 响应格式异常。', {
      code: 'parse',
    })
  }

  return data
}
