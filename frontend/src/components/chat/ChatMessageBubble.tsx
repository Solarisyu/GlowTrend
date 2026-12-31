import {
  AlertTriangle,
  Bot,
  RefreshCw,
  UserRound,
} from 'lucide-react'
import type { ChatMessage } from '../../types/chat'
import { formatDateTime } from '../../utils/format'
import { QueryResultPanel } from '../results/QueryResultPanel'
import { MarkdownContent } from './MarkdownContent'

interface ChatMessageBubbleProps {
  message: ChatMessage
  onRetry: (messageId: string) => void
  isSending: boolean
}

export function ChatMessageBubble({
  message,
  onRetry,
  isSending,
}: ChatMessageBubbleProps) {
  const isUser = message.role === 'user'
  const hasQueryRecords =
    (message.queryRecords?.length ?? 0) > 0

  return (
    <div
      className={`flex gap-3 ${
        isUser ? 'flex-row-reverse' : ''
      }`}
    >
      <div
        className={`mt-1 grid h-8 w-8 shrink-0 place-items-center rounded-xl ${
          isUser
            ? 'bg-ink-900 text-white'
            : 'bg-brand-50 text-brand-600'
        }`}
      >
        {isUser ? (
          <UserRound size={15} />
        ) : (
          <Bot size={15} />
        )}
      </div>

      <div
        className={`flex min-w-0 flex-col ${
          isUser ? 'items-end' : 'items-start'
        } ${
          hasQueryRecords
            ? 'w-full max-w-full'
            : 'max-w-[88%]'
        }`}
      >
        <div
          className={`break-words rounded-2xl px-4 py-3 text-sm leading-7 ${
            isUser
              ? 'rounded-tr-md bg-brand-600 text-white shadow-soft'
              : message.isError
                ? 'rounded-tl-md border border-rose-200 bg-rose-50 text-rose-800'
                : 'rounded-tl-md border border-line bg-white text-ink-800 shadow-soft'
          }`}
        >
          {message.isError ? (
            <div className="mb-1.5 flex items-center gap-2 text-xs font-semibold text-rose-700">
              <AlertTriangle size={14} />
              请求失败
            </div>
          ) : null}
          {isUser || message.isError ? (
            <div className="whitespace-pre-wrap">
              {message.content}
            </div>
          ) : (
            <MarkdownContent content={message.content} />
          )}
        </div>

        {message.isError && message.retryText ? (
          <button
            type="button"
            disabled={isSending}
            className="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-50 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={() => onRetry(message.id)}
          >
            <RefreshCw
              size={13}
              className={isSending ? 'animate-spin' : ''}
            />
            重试
          </button>
        ) : null}

        {hasQueryRecords ? (
          <div className="mt-3 w-full space-y-3">
            {message.queryRecords?.map((record, index) => (
              <QueryResultPanel
                key={`${message.id}-${index}`}
                record={record}
                index={index}
                defaultSqlOpen={false}
              />
            ))}
          </div>
        ) : null}

        <span
          className={`mt-1.5 text-[10px] text-ink-400 ${
            isUser ? 'text-right' : ''
          }`}
        >
          {formatDateTime(message.createdAt)}
        </span>
      </div>
    </div>
  )
}
