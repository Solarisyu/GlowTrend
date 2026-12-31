import {
  useEffect,
  useRef,
} from 'react'
import type { KeyboardEvent } from 'react'
import {
  Loader2,
  Send,
} from 'lucide-react'

interface ChatComposerProps {
  value: string
  onChange: (value: string) => void
  onSend: () => void
  isSending: boolean
}

const MAX_MESSAGE_LENGTH = 4000

export function ChatComposer({
  value,
  onChange,
  onSend,
  isSending,
}: ChatComposerProps) {
  const textareaRef =
    useRef<HTMLTextAreaElement | null>(null)

  useEffect(() => {
    const textarea = textareaRef.current

    if (!textarea) {
      return
    }

    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(
      textarea.scrollHeight,
      176,
    )}px`
  }, [value])

  const isOverLimit =
    value.length >= MAX_MESSAGE_LENGTH - 200

  const handleKeyDown = (
    event: KeyboardEvent<HTMLTextAreaElement>,
  ) => {
    if (
      event.key === 'Enter' &&
      !event.shiftKey
    ) {
      if (event.nativeEvent.isComposing) {
        return
      }

      event.preventDefault()
      onSend()
    }
  }

  return (
    <form
      className="border-t border-line bg-white p-3 sm:p-4"
      onSubmit={(event) => {
        event.preventDefault()
        onSend()
      }}
    >
      <div className="rounded-2xl border border-line bg-[#fcfbff] p-2 transition focus-within:border-brand-300 focus-within:ring-2 focus-within:ring-brand-100">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(event) =>
            onChange(event.target.value)
          }
          onKeyDown={handleKeyDown}
          maxLength={MAX_MESSAGE_LENGTH}
          rows={1}
          aria-label="输入你的问题"
          placeholder="用自然语言提问，例如：查询评论数量最多的前 5 个品牌"
          className="scrollbar-thin max-h-44 min-h-12 w-full resize-none bg-transparent px-2.5 py-2 text-sm leading-6 text-ink-800 outline-none placeholder:text-ink-400"
        />
        <div className="flex items-center justify-between gap-3 px-2 pb-1 pt-1">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-ink-400">
            <span>Enter 发送 · Shift + Enter 换行</span>
            <span
              className={
                isOverLimit
                  ? 'font-semibold text-amber-600'
                  : ''
              }
            >
              {value.length}/{MAX_MESSAGE_LENGTH}
            </span>
          </div>
          <button
            type="submit"
            aria-label="发送消息"
            disabled={
              isSending || !value.trim()
            }
            className="inline-flex h-9 items-center gap-2 rounded-xl bg-brand-600 px-3.5 text-xs font-semibold text-white shadow-soft transition hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-300 disabled:cursor-not-allowed disabled:opacity-45"
          >
            {isSending ? (
              <Loader2
                size={15}
                className="animate-spin"
              />
            ) : (
              <Send size={15} />
            )}
            {isSending ? '分析中' : '发送'}
          </button>
        </div>
      </div>
    </form>
  )
}
