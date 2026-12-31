import {
  useEffect,
  useRef,
  useState,
} from 'react'
import {
  Info,
  Plus,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { PageHeader } from '../components/common/PageHeader'
import { ChatComposer } from '../components/chat/ChatComposer'
import { ChatMessageBubble } from '../components/chat/ChatMessageBubble'
import { SuggestedPrompts } from '../components/chat/SuggestedPrompts'
import { TypingIndicator } from '../components/chat/TypingIndicator'
import { useChatStore } from '../context/ChatContext'

export function AnalystPage() {
  const {
    activeConversation,
    isSending,
    sendMessage,
    retryMessage,
    startNewConversation,
  } = useChatStore()

  const [draft, setDraft] = useState('')
  const scrollContainerRef =
    useRef<HTMLDivElement | null>(null)
  const endRef = useRef<HTMLDivElement | null>(null)

  const messages = activeConversation?.messages ?? []

  useEffect(() => {
    const container = scrollContainerRef.current

    if (!container) {
      return
    }

    container.scrollTo({
      top: container.scrollHeight,
      behavior: 'smooth',
    })
  }, [isSending, messages.length])

  const handleSend = (text?: string) => {
    const value = (text ?? draft).trim()

    if (!value || isSending) {
      return
    }

    setDraft('')
    void sendMessage(value)
  }

  const handleNewConversation = () => {
    if (isSending) {
      return
    }

    setDraft('')
    startNewConversation()
  }

  return (
    <div>
      <PageHeader
        eyebrow="AI Analyst"
        title={activeConversation?.title ?? '新对话'}
        description="用自然语言提问，GlowTrend 会选择固定分析工具或生成受校验的只读 SQL，并基于真实数据库结果回答。"
        actions={
          <button
            type="button"
            disabled={isSending}
            className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={handleNewConversation}
          >
            <Plus size={16} />
            新建会话
          </button>
        }
      />

      <section className="flex h-[calc(100vh-270px)] min-h-[560px] flex-col overflow-hidden rounded-3xl border border-line bg-white shadow-card">
        <div
          ref={scrollContainerRef}
          className="scrollbar-thin flex-1 overflow-y-auto px-4 py-6 sm:px-6"
        >
          {messages.length === 0 ? (
            <div className="mx-auto flex max-w-3xl flex-col items-center py-4 text-center sm:py-10">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-600">
                <Sparkles size={25} />
              </div>
              <h2 className="mt-5 text-xl font-semibold tracking-tight text-ink-950">
                今天想了解美妆市场的什么？
              </h2>
              <p className="mt-2 max-w-xl text-sm leading-6 text-ink-500">
                可以直接问评论趋势、品牌排名、产品数量或推荐率。也可以描述自定义的筛选和聚合需求，Agent
                会选择合适的工具并基于真实查询结果回答。
              </p>
              <div className="mt-6 w-full">
                <SuggestedPrompts
                  onSelect={handleSend}
                  disabled={isSending}
                />
              </div>
              <p className="mt-6 flex items-center gap-1.5 text-[11px] text-ink-400">
                <ShieldCheck size={13} />
                动态 SQL 会经过只读安全校验和业务语义校验
              </p>
            </div>
          ) : (
            <div className="mx-auto max-w-5xl space-y-6">
              {messages.map((message) => (
                <ChatMessageBubble
                  key={message.id}
                  message={message}
                  isSending={isSending}
                  onRetry={(messageId) => {
                    void retryMessage(messageId)
                  }}
                />
              ))}
              {isSending ? <TypingIndicator /> : null}
              <div ref={endRef} />
            </div>
          )}
        </div>

        <ChatComposer
          value={draft}
          onChange={setDraft}
          onSend={() => handleSend()}
          isSending={isSending}
        />
      </section>

      <p className="mt-3 flex items-start justify-center gap-2 text-center text-[11px] leading-5 text-ink-400">
        <Info size={13} className="mt-0.5 shrink-0" />
        会话历史保存在当前浏览器；后端 MemorySaver
        为进程内存储，服务重启后服务器端会话记忆可能丢失。
      </p>
    </div>
  )
}
