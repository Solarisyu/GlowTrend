import { useMemo } from 'react'
import {
  ArrowRight,
  Sparkles,
  Table2,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { EmptyState } from '../components/common/EmptyState'
import { PageHeader } from '../components/common/PageHeader'
import { QueryResultPanel } from '../components/results/QueryResultPanel'
import { useChatStore } from '../context/ChatContext'
import {
  countConversationQueries,
  getQueryEntries,
} from '../utils/conversation'
import { formatDateTime } from '../utils/format'

export function ResultsPage() {
  const navigate = useNavigate()
  const {
    conversations,
    activeConversation,
    activeConversationId,
    selectConversation,
  } = useChatStore()

  const entries = useMemo(
    () =>
      getQueryEntries(
        activeConversation ? [activeConversation] : [],
      ),
    [activeConversation],
  )

  const hasAnyResult = conversations.some(
    (conversation) =>
      countConversationQueries(conversation) > 0,
  )

  return (
    <div>
      <PageHeader
        eyebrow="Query Results"
        title="查询结果"
        description="查看 AI 分析过程中返回的结构化 SQL 查询记录、字段、校验状态和真实结果数据。"
        actions={
          <button
            type="button"
            className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700"
            onClick={() => navigate('/analyst')}
          >
            <Sparkles size={16} />
            继续分析
            <ArrowRight size={15} />
          </button>
        }
      />

      {conversations.length > 0 ? (
        <div className="mb-6 flex flex-col gap-3 rounded-2xl border border-line bg-white p-4 shadow-soft sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 text-sm font-medium text-ink-600">
            <Table2
              size={16}
              className="text-brand-600"
            />
            当前结果会话
          </div>
          <select
            aria-label="选择结果会话"
            value={activeConversationId ?? ''}
            onChange={(event) =>
              selectConversation(event.target.value)
            }
            className="w-full rounded-xl border border-line bg-white px-3 py-2 text-sm text-ink-700 outline-none transition focus:border-brand-300 focus:ring-2 focus:ring-brand-100 sm:max-w-md"
          >
            {conversations.map((conversation) => {
              const count =
                countConversationQueries(conversation)

              return (
                <option
                  key={conversation.id}
                  value={conversation.id}
                >
                  {conversation.title}
                  {count > 0
                    ? ` · ${count} 条查询`
                    : ' · 暂无查询'}
                </option>
              )
            })}
          </select>
        </div>
      ) : null}

      {entries.length === 0 ? (
        <EmptyState
          icon={<Table2 size={22} />}
          title="还没有查询结果"
          description={
            hasAnyResult
              ? '当前会话没有查询记录，可以在上方切换到其他会话，或回到 AI Analyst 继续分析。'
              : '在 AI Analyst 中提出需要自定义筛选、聚合、复杂 JOIN 或固定工具无法回答的问题后，SQL 和真实查询结果会显示在这里。'
          }
          action={
            <button
              type="button"
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
              onClick={() => navigate('/analyst')}
            >
              <Sparkles size={14} />
              打开 AI Analyst
            </button>
          }
        />
      ) : (
        <div className="space-y-7">
          {entries.map((entry) => (
            <section
              key={entry.messageId}
              className="space-y-3"
            >
              <div className="flex flex-wrap items-end justify-between gap-2 px-1">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-ink-900">
                    {entry.question}
                  </p>
                  <p className="mt-1 text-xs text-ink-400">
                    {formatDateTime(entry.createdAt)}
                    {' · '}
                    {entry.records.length} 条查询记录
                  </p>
                </div>
                <span className="rounded-full border border-line bg-white px-2.5 py-1 text-[11px] font-medium text-ink-400">
                  本地会话：{entry.conversationTitle}
                </span>
              </div>

              <div className="space-y-3">
                {entry.records.map((record, index) => (
                  <QueryResultPanel
                    key={`${entry.messageId}-${index}`}
                    record={record}
                    index={index}
                    defaultSqlOpen
                  />
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
