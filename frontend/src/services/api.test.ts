import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'
import {
  ApiError,
  API_BASE_URL,
  checkHealth,
  getDashboard,
  sendChatMessage,
} from './api'
import { makeDashboardResponse } from '../test/dashboardFixture'

function jsonResponse(
  body: unknown,
  status = 200,
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('sendChatMessage', () => {
  it('发送消息并解析后端响应', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        conversation_id: 'conversation-1',
        answer: '查询完成。',
        query_records: [
          {
            sql: 'SELECT brand_name FROM brands LIMIT 1',
            columns: ['brand_name'],
            row_count: 1,
            rows: [{ brand_name: 'A' }],
            truncated: false,
            row_limit: 200,
            validation: {
              security_validated: true,
              business_validated: true,
            },
          },
        ],
      }),
    )

    vi.stubGlobal('fetch', fetchMock)

    const result = await sendChatMessage(
      '查询品牌',
      'conversation-1',
    )

    expect(fetchMock).toHaveBeenCalledWith(
      `${API_BASE_URL}/api/chat`,
      expect.objectContaining({
        method: 'POST',
      }),
    )

    const requestInit = fetchMock.mock.calls[0][1] as RequestInit

    expect(JSON.parse(String(requestInit.body))).toEqual({
      message: '查询品牌',
      conversation_id: 'conversation-1',
    })

    expect(result).toMatchObject({
      success: true,
      conversation_id: 'conversation-1',
      answer: '查询完成。',
    })
    expect(result.query_records).toHaveLength(1)
    expect(result.query_records[0].columns).toEqual([
      'brand_name',
    ])
    expect(result.query_records[0].rows).toEqual([
      { brand_name: 'A' },
    ])
  })

  it('缺少 query_records 时返回空数组', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          success: true,
          conversation_id: 'conversation-2',
          answer: '你好',
        }),
      ),
    )

    const result = await sendChatMessage('你好')

    expect(result.query_records).toEqual([])
  })

  it('处理 422 校验错误', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            detail: [
              {
                loc: ['body', 'message'],
                msg: 'String should have at least 1 character',
              },
            ],
          },
          422,
        ),
      ),
    )

    try {
      await sendChatMessage('')
      throw new Error('应当抛出 ApiError')
    } catch (error) {
      expect(error).toMatchObject({
        name: 'ApiError',
        code: 'http',
        status: 422,
      })
      expect((error as Error).message).toContain(
        '请求参数不合法',
      )
    }
  })

  it('处理 500 通用错误响应', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(
          { detail: 'Agent 调用失败，请稍后重试。' },
          500,
        ),
      ),
    )

    await expect(sendChatMessage('你好')).rejects.toThrow(
      'Agent 调用失败，请稍后重试。',
    )
  })

  it('处理网络断开', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Failed to fetch')),
    )

    try {
      await sendChatMessage('你好')
      throw new Error('应当抛出 ApiError')
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError)
      expect(error).toMatchObject({
        code: 'network',
      })
      expect((error as Error).message).toContain(
        '无法连接后端服务',
      )
    }
  })

  it('处理异常响应格式', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({ success: true }),
      ),
    )

    await expect(sendChatMessage('你好')).rejects.toMatchObject({
      code: 'parse',
    })
  })
})

describe('checkHealth', () => {
  it('解析健康检查响应', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          status: 'ok',
          service: 'GlowTrend API',
        }),
      ),
    )

    await expect(checkHealth()).resolves.toEqual({
      status: 'ok',
      service: 'GlowTrend API',
    })
  })
})

describe('getDashboard', () => {
  it('请求 /api/dashboard 并传递查询参数', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse(makeDashboardResponse()),
      )

    vi.stubGlobal('fetch', fetchMock)

    const result = await getDashboard({
      brand_limit: 5,
      brand_min_reviews: 1000,
      product_limit: 8,
      product_min_reviews: 50,
      trend_granularity: 'month',
      category_limit: 50,
    })

    const url = new URL(
      fetchMock.mock.calls[0][0] as string,
    )

    expect(url.pathname).toBe('/api/dashboard')
    expect(Object.fromEntries(url.searchParams)).toEqual({
      brand_limit: '5',
      brand_min_reviews: '1000',
      product_limit: '8',
      product_min_reviews: '50',
      trend_granularity: 'month',
      category_limit: '50',
    })

    expect(result.data.overview.brand_count).toBe(304)
    expect(result.data.overview.review_count).toBe(
      1094411,
    )
    expect(result.data.trends.partial_periods).toEqual([
      '2008',
      '2023',
    ])
    expect(
      result.data.categories.review_distribution[0]
        .secondary_category,
    ).toBe('Moisturizers')
  })

  it('无参数时请求不带查询参数', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        jsonResponse(makeDashboardResponse()),
      )

    vi.stubGlobal('fetch', fetchMock)

    await getDashboard()

    expect(fetchMock.mock.calls[0][0]).toBe(
      `${API_BASE_URL}/api/dashboard`,
    )
  })

  it('处理 Dashboard 500 错误', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            detail:
              'Dashboard 数据加载失败，请稍后重试。',
          },
          500,
        ),
      ),
    )

    await expect(getDashboard()).rejects.toThrow(
      'Dashboard 数据加载失败，请稍后重试。',
    )
  })

  it('处理 Dashboard 响应格式异常', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          success: true,
          generated_at: '2026-12-30T15:26:11Z',
        }),
      ),
    )

    await expect(getDashboard()).rejects.toMatchObject({
      code: 'parse',
    })
  })

  it('支持 AbortSignal 取消请求', async () => {
    const controller = new AbortController()

    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_url: string, init: RequestInit) =>
          new Promise((_resolve, reject) => {
            init.signal?.addEventListener(
              'abort',
              () =>
                reject(
                  new DOMException(
                    'Aborted',
                    'AbortError',
                  ),
                ),
            )
          }),
      ),
    )

    const promise = getDashboard(
      {},
      controller.signal,
    )
    controller.abort()

    await expect(promise).rejects.toMatchObject({
      code: 'aborted',
    })
  })
})
