import {
  lazy,
  Suspense,
  useMemo,
} from 'react'
import {
  ArrowRight,
  BarChart3,
  Clock,
  Database,
  History,
  Layers,
  LineChart,
  MessageSquareText,
  RefreshCw,
  Server,
  ShieldCheck,
  Sparkles,
  Table2,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { useChatStore } from '../context/ChatContext'
import { useBackendHealth } from '../hooks/useBackendHealth'
import {
  formatNumber,
  formatRelativeTime,
  truncateText,
} from '../utils/format'
import { getQueryEntries } from '../utils/conversation'
import { EmptyState } from '../components/common/EmptyState'
import { DashboardSkeleton } from '../components/dashboard/DashboardSkeleton'

const DashboardView = lazy(() =>
  import('../components/dashboard/DashboardView').then(
    (module) => ({
      default: module.DashboardView,
    }),
  ),
)

interface QuickAction {
  title: string
  description: string
  to: string
  icon: LucideIcon
}

const QUICK_ACTIONS: QuickAction[] = [
  {
    title: 'AI Analyst',
    description: '用自然语言分析评论、品牌与产品数据。',
    to: '/analyst',
    icon: Sparkles,
  },
  {
    title: 'Query Results',
    description: '查看 SQL、字段、校验状态与结果表格。',
    to: '/results',
    icon: Table2,
  },
  {
    title: 'Query History',
    description: '管理本地会话与历史消息。',
    to: '/history',
    icon: History,
  },
  {
    title: 'Database',
    description: '数据库结构浏览，Schema API 待接入。',
    to: '/database',
    icon: Database,
  },
]

const CAPABILITIES = [
  {
    title: '评论趋势分析',
    description:
      '按年或按月查看评论数量、平均评分、推荐率与推荐数据覆盖率。',
    icon: LineChart,
  },
  {
    title: '品牌与产品对比',
    description:
      '查询评论量排名、品牌评分极值，以及包含无评论产品的品牌产品数量。',
    icon: Layers,
  },
  {
    title: '自然语言查询',
    description:
      '固定工具无法覆盖的自定义筛选、聚合与复杂 JOIN，可通过 Text-to-SQL 生成只读查询。',
    icon: MessageSquareText,
  },
  {
    title: '口径与安全校验',
    description:
      'SQLGlot 只读安全校验与 GlowTrend 业务语义校验共同约束动态 SQL。',
    icon: ShieldCheck,
  },
]

export function OverviewPage() {
  const navigate = useNavigate()
  const { conversations, selectConversation } =
    useChatStore()
  const {
    status,
    service,
    checkedAt,
    refresh,
    baseUrl,
  } = useBackendHealth()

  const queryEntries = useMemo(
    () => getQueryEntries(conversations),
    [conversations],
  )
  const recentQueries = queryEntries.slice(0, 4)
  const totalMessages = conversations.reduce(
    (total, conversation) =>
      total + conversation.messages.length,
    0,
  )
  const latestEntry = recentQueries[0]

  const backendLabel =
    status === 'online'
      ? '在线'
      : status === 'offline'
        ? '离线'
        : '检查中'

  const backendStyles =
    status === 'online'
      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
      : status === 'offline'
        ? 'bg-rose-50 text-rose-700 border-rose-200'
        : 'bg-amber-50 text-amber-700 border-amber-200'

  return (
    <div className="space-y-6">
      <section className="relative overflow-hidden rounded-3xl border border-line bg-white p-6 shadow-card sm:p-8">
        <div className="bg-grid-faint pointer-events-none absolute inset-y-0 right-0 hidden w-1/2 opacity-60 lg:block" />
        <div className="relative max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-brand-700">
            <Sparkles size={13} />
            AI-powered Beauty Market Intelligence
          </span>
          <h1 className="text-balance mt-5 text-3xl font-semibold tracking-tight text-ink-950 sm:text-4xl">
            从真实数据出发，读懂美妆市场
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-ink-500 sm:text-base">
            从真实 PostgreSQL
            评论数据出发，查看品牌、产品、时间趋势与品类结构。固定指标由确定性只读
            SQL 计算，AI Analyst
            可继续对自定义问题做深入分析。
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-300"
              onClick={() => navigate('/analyst')}
            >
              <Sparkles size={16} />
              开始 AI 分析
              <ArrowRight size={15} />
            </button>
            <button
              type="button"
              className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700"
              onClick={() => navigate('/history')}
            >
              <History size={16} />
              查看本地历史
            </button>
          </div>
          <div className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-xs text-ink-400">
            <span className="flex items-center gap-1.5">
              <ShieldCheck
                size={14}
                className="text-brand-500"
              />
              固定指标 · 确定性只读 SQL
            </span>
            <span className="flex items-center gap-1.5">
              <Database
                size={14}
                className="text-brand-500"
              />
              数据来源 · PostgreSQL
            </span>
            <span className="flex items-center gap-1.5">
              <Sparkles
                size={14}
                className="text-brand-500"
              />
              AI Analyst · 自定义追问
            </span>
          </div>
        </div>
      </section>

      <Suspense fallback={<DashboardSkeleton />}>
        <DashboardView />
      </Suspense>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {QUICK_ACTIONS.map(
          ({ title, description, to, icon: Icon }) => (
            <button
              key={to}
              type="button"
              className="group rounded-2xl border border-line bg-white p-5 text-left shadow-soft transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-card"
              onClick={() => navigate(to)}
            >
              <div className="flex items-start justify-between gap-3">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-50 text-brand-600 transition group-hover:bg-brand-600 group-hover:text-white">
                  <Icon size={18} />
                </span>
                <ArrowRight
                  size={15}
                  className="mt-1 text-ink-300 transition group-hover:translate-x-0.5 group-hover:text-brand-500"
                />
              </div>
              <h2 className="mt-4 text-sm font-semibold text-ink-950">
                {title}
              </h2>
              <p className="mt-1.5 text-xs leading-5 text-ink-500">
                {description}
              </p>
            </button>
          ),
        )}
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-line bg-white p-5 shadow-soft">
          <div className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 text-xs font-semibold text-ink-500">
              <Server size={15} className="text-brand-500" />
              后端状态
            </span>
            <button
              type="button"
              aria-label="刷新后端状态"
              className="grid h-7 w-7 place-items-center rounded-lg text-ink-400 transition hover:bg-brand-50 hover:text-brand-600"
              onClick={() => void refresh()}
            >
              <RefreshCw
                size={13}
                className={
                  status === 'checking'
                    ? 'animate-spin'
                    : ''
                }
              />
            </button>
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span
              className={`inline-flex items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold ${backendStyles}`}
            >
              {backendLabel}
            </span>
            <span className="truncate text-xs text-ink-400">
              {service || baseUrl}
            </span>
          </div>
          <p className="mt-2 text-[11px] text-ink-400">
            {checkedAt
              ? `最近检查：${formatRelativeTime(checkedAt)}`
              : '正在检查服务状态…'}
          </p>
        </div>

        <div className="rounded-2xl border border-line bg-white p-5 shadow-soft">
          <span className="flex items-center gap-2 text-xs font-semibold text-ink-500">
            <MessageSquareText
              size={15}
              className="text-brand-500"
            />
            本地会话
          </span>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-semibold tracking-tight text-ink-950">
              {conversations.length}
            </span>
            <span className="text-xs text-ink-400">
              个会话 · {totalMessages} 条消息
            </span>
          </div>
          <p className="mt-2 text-[11px] text-ink-400">
            仅保存在当前浏览器，不属于服务器持久化存储。
          </p>
        </div>

        <div className="rounded-2xl border border-line bg-white p-5 shadow-soft">
          <span className="flex items-center gap-2 text-xs font-semibold text-ink-500">
            <Clock size={15} className="text-brand-500" />
            最近查询
          </span>
          {latestEntry ? (
            <>
              <p className="mt-3 truncate text-sm font-semibold text-ink-900">
                {latestEntry.question}
              </p>
              <p className="mt-2 text-[11px] text-ink-400">
                {formatRelativeTime(latestEntry.createdAt)}
                {' · '}
                {formatNumber(
                  latestEntry.records[0]?.row_count ?? 0,
                )}{' '}
                行
              </p>
            </>
          ) : (
            <p className="mt-3 text-xs leading-6 text-ink-400">
              还没有结构化查询记录。在 AI Analyst
              中提出自定义分析问题后，结果会出现在这里。
            </p>
          )}
        </div>
      </section>

      <section className="rounded-3xl border border-line bg-white p-5 shadow-card sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
              Local history
            </p>
            <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
              最近查询记录
            </h2>
          </div>
          {queryEntries.length > 0 ? (
            <button
              type="button"
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-50"
              onClick={() => navigate('/results')}
            >
              查看全部
              <ArrowRight size={14} />
            </button>
          ) : null}
        </div>

        <div className="mt-4">
          {recentQueries.length === 0 ? (
            <EmptyState
              icon={<BarChart3 size={22} />}
              title="还没有查询记录"
              description="在 AI Analyst 中提出需要自定义筛选、聚合或复杂 JOIN 的问题后，SQL、字段和结果会保存在本地历史中，并显示在这里。"
              action={
                <button
                  type="button"
                  className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
                  onClick={() => navigate('/analyst')}
                >
                  <Sparkles size={14} />
                  开始第一次分析
                </button>
              }
            />
          ) : (
            <div className="grid gap-3 lg:grid-cols-2">
              {recentQueries.map((entry) => {
                const firstRecord = entry.records[0]

                return (
                  <button
                    key={entry.messageId}
                    type="button"
                    className="rounded-2xl border border-line bg-[#fcfbff] p-4 text-left transition hover:border-brand-200 hover:bg-brand-50/30"
                    onClick={() => {
                      selectConversation(
                        entry.conversationId,
                      )
                      navigate('/results')
                    }}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <p className="line-clamp-1 text-sm font-semibold text-ink-900">
                        {entry.question}
                      </p>
                      <span className="shrink-0 text-[11px] text-ink-400">
                        {formatRelativeTime(
                          entry.createdAt,
                        )}
                      </span>
                    </div>
                    {firstRecord ? (
                      <code className="mt-3 block truncate rounded-lg bg-white px-2.5 py-2 font-mono text-[11px] text-ink-500">
                        {truncateText(firstRecord.sql, 90)}
                      </code>
                    ) : null}
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-ink-400">
                      <span className="rounded-full bg-white px-2 py-1">
                        {firstRecord
                          ? `${formatNumber(firstRecord.row_count)} 行`
                          : '无结果'}
                      </span>
                      {entry.records.length > 1 ? (
                        <span className="rounded-full bg-white px-2 py-1">
                          {entry.records.length} 条查询记录
                        </span>
                      ) : null}
                      {firstRecord?.truncated ? (
                        <span className="rounded-full bg-amber-50 px-2 py-1 text-amber-700">
                          结果已截断
                        </span>
                      ) : null}
                    </div>
                  </button>
                )
              })}
            </div>
          )}
        </div>
      </section>

      <section>
        <div className="mb-4">
          <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            Capabilities
          </p>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-950">
            数据分析能力
          </h2>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {CAPABILITIES.map(
            ({ title, description, icon: Icon }) => (
              <article
                key={title}
                className="rounded-2xl border border-line bg-white p-5 shadow-soft"
              >
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-50 text-brand-600">
                  <Icon size={18} />
                </span>
                <h3 className="mt-4 text-sm font-semibold text-ink-950">
                  {title}
                </h3>
                <p className="mt-2 text-xs leading-6 text-ink-500">
                  {description}
                </p>
              </article>
            ),
          )}
        </div>
      </section>
    </div>
  )
}
