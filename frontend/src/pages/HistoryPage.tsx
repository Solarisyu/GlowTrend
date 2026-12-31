import { useMemo } from 'react'
import {
  ArrowRight,
  Clock,
  Info,
  MessageSquareText,
  Plus,
  Table2,
  Trash2,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { EmptyState } from '../components/common/EmptyState'
import { PageHeader } from '../components/common/PageHeader'
import { useChatStore } from '../context/ChatContext'
import { MAX_LOCAL_CONVERSATIONS } from '../services/storage'
import {
  countConversationQueries,
  getLastMessagePreview,
} from '../utils/conversation'
import {
  formatDateTime,
  formatRelativeTime,
} from '../utils/format'

export function HistoryPage() {
  const navigate = useNavigate()
  const {
    conversations,
    activeConversationId,
    isSending,
    startNewConversation,
    selectConversation,
    deleteConversation,
    clearHistory,
  } = useChatStore()

  const sortedConversations = useMemo(
    () =>
      [...conversations].sort(
        (left, right) =>
          new Date(right.updatedAt).getTime() -
          new Date(left.updatedAt).getTime(),
      ),
    [conversations],
  )

  const handleNewConversation = () => {
    startNewConversation()
    navigate('/analyst')
  }

  const handleOpen = (conversationId: string) => {
    selectConversation(conversationId)
    navigate('/analyst')
  }

  const handleViewResults = (conversationId: string) => {
    selectConversation(conversationId)
    navigate('/results')
  }

  const handleDelete = (conversationId: string) => {
    const confirmed = window.confirm(
      '删除后无法恢复，确定删除该本地会话吗？',
    )

    if (confirmed) {
      deleteConversation(conversationId)
    }
  }

  const handleClear = () => {
    const confirmed = window.confirm(
      '确定清空所有本地会话历史吗？该操作不会删除后端 MemorySaver 中的会话。',
    )

    if (confirmed) {
      clearHistory()
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Query History"
        title="查询历史"
        description="在浏览器本地管理会话、消息和查询记录。可以新建、切换、回看或删除本地历史。"
        actions={
          <>
            {conversations.length > 0 ? (
              <button
                type="button"
                disabled={isSending}
                className="inline-flex items-center gap-2 rounded-xl border border-rose-200 bg-white px-4 py-2.5 text-sm font-semibold text-rose-600 transition hover:bg-rose-50 disabled:cursor-not-allowed disabled:opacity-50"
                onClick={handleClear}
              >
                <Trash2 size={15} />
                清空历史
              </button>
            ) : null}
            <button
              type="button"
              disabled={isSending}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
              onClick={handleNewConversation}
            >
              <Plus size={16} />
              新建会话
            </button>
          </>
        }
      />

      <div className="mb-6 flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/70 p-4 text-sm text-amber-900">
        <Info size={18} className="mt-0.5 shrink-0" />
        <div>
          <p className="font-semibold">
            本地历史提示
          </p>
          <p className="mt-1 leading-6 text-amber-800">
            以下会话保存在当前浏览器的
            localStorage 中，用于页面刷新后继续查看。后端
            MemorySaver
            是进程内存储，服务重启后服务器端会话记忆会丢失；本地历史不应被视为永久服务器存档。
          </p>
        </div>
      </div>

      {sortedConversations.length === 0 ? (
        <EmptyState
          icon={<MessageSquareText size={22} />}
          title="还没有本地会话"
          description="新建一个会话并向 AI Analyst 提问，对话和查询历史会保存到当前浏览器。"
          action={
            <button
              type="button"
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
              onClick={handleNewConversation}
            >
              <Plus size={14} />
              新建会话
            </button>
          }
        />
      ) : (
        <div className="space-y-4">
          {sortedConversations.map((conversation) => {
            const isActive =
              conversation.id === activeConversationId
            const queryCount =
              countConversationQueries(conversation)

            return (
              <article
                key={conversation.id}
                className={`rounded-3xl border bg-white p-5 shadow-soft transition ${
                  isActive
                    ? 'border-brand-200 ring-1 ring-brand-100'
                    : 'border-line hover:border-brand-200'
                }`}
              >
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="truncate text-base font-semibold text-ink-950">
                        {conversation.title}
                      </h2>
                      {isActive ? (
                        <span className="rounded-full border border-brand-200 bg-brand-50 px-2.5 py-1 text-[10px] font-semibold text-brand-700">
                          当前会话
                        </span>
                      ) : null}
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-400">
                      <span className="flex items-center gap-1.5">
                        <MessageSquareText size={13} />
                        {conversation.messages.length} 条消息
                      </span>
                      {queryCount > 0 ? (
                        <span className="flex items-center gap-1.5">
                          <Table2 size={13} />
                          {queryCount} 条查询记录
                        </span>
                      ) : null}
                      <span
                        className="flex items-center gap-1.5"
                        title={formatDateTime(
                          conversation.updatedAt,
                        )}
                      >
                        <Clock size={13} />
                        {formatRelativeTime(
                          conversation.updatedAt,
                        )}
                      </span>
                    </div>

                    <p className="mt-3 line-clamp-2 max-w-3xl text-sm leading-6 text-ink-500">
                      {getLastMessagePreview(conversation)}
                    </p>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    <button
                      type="button"
                      className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-3 py-2 text-xs font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                      onClick={() =>
                        handleOpen(conversation.id)
                      }
                    >
                      打开对话
                      <ArrowRight size={14} />
                    </button>
                    {queryCount > 0 ? (
                      <button
                        type="button"
                        className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-3 py-2 text-xs font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                        onClick={() =>
                          handleViewResults(
                            conversation.id,
                          )
                        }
                      >
                        <Table2 size={14} />
                        查看结果
                      </button>
                    ) : null}
                    <button
                      type="button"
                      aria-label="删除会话"
                      className="grid h-9 w-9 place-items-center rounded-xl border border-line text-ink-400 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                      onClick={() =>
                        handleDelete(conversation.id)
                      }
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              </article>
            )
          })}
        </div>
      )}

      <p className="mt-4 text-center text-[11px] text-ink-400">
        最多保留最近 {MAX_LOCAL_CONVERSATIONS}{' '}
        个本地会话；删除本地历史不会删除后端进程内记忆。
      </p>
    </div>
  )
}
