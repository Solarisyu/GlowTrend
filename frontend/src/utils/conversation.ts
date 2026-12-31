import type { QueryRecord } from '../types/api'
import type { Conversation } from '../types/chat'

export interface QueryEntry {
  conversationId: string
  conversationTitle: string
  messageId: string
  question: string
  createdAt: string
  records: QueryRecord[]
}

export function getQueryEntries(
  conversations: Conversation[],
): QueryEntry[] {
  const entries: QueryEntry[] = []

  for (const conversation of conversations) {
    let lastUserQuestion = ''

    for (const message of conversation.messages) {
      if (message.role === 'user') {
        lastUserQuestion = message.content
        continue
      }

      if (
        message.role === 'assistant' &&
        message.queryRecords &&
        message.queryRecords.length > 0
      ) {
        entries.push({
          conversationId: conversation.id,
          conversationTitle: conversation.title,
          messageId: message.id,
          question:
            message.question || lastUserQuestion || '未记录问题',
          createdAt: message.createdAt,
          records: message.queryRecords,
        })
      }
    }
  }

  return entries.sort(
    (left, right) =>
      new Date(right.createdAt).getTime() -
      new Date(left.createdAt).getTime(),
  )
}

export function countConversationQueries(
  conversation: Conversation,
): number {
  return conversation.messages.reduce(
    (total, message) =>
      total + (message.queryRecords?.length ?? 0),
    0,
  )
}

export function getLastMessagePreview(
  conversation: Conversation,
): string {
  const lastMessage = conversation.messages.at(-1)

  if (!lastMessage) {
    return '还没有消息，打开对话开始分析。'
  }

  const plainText = lastMessage.content
    .replace(/```[\s\S]*?```/g, ' [代码块] ')
    .replace(/`/g, '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/[#>*|_~]/g, ' ')
    .replace(/-{3,}/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()

  return plainText || '还没有消息，打开对话开始分析。'
}
