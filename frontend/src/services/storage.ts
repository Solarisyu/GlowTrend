import type {
  ChatMessage,
  Conversation,
} from '../types/chat'
import type { QueryRecord } from '../types/api'

const CONVERSATIONS_KEY = 'glowtrend.conversations.v1'
const ACTIVE_CONVERSATION_KEY = 'glowtrend.activeConversationId.v1'

export const MAX_LOCAL_CONVERSATIONS = 50

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export function createUuid(): string {
  if (
    typeof crypto !== 'undefined' &&
    typeof crypto.randomUUID === 'function'
  ) {
    return crypto.randomUUID()
  }

  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(
    /[xy]/g,
    (character) => {
      const random = (Math.random() * 16) | 0
      const value = character === 'x' ? random : (random & 0x3) | 0x8
      return value.toString(16)
    },
  )
}

function normalizeQueryRecord(value: unknown): QueryRecord | null {
  if (!isRecord(value) || typeof value.sql !== 'string') {
    return null
  }

  const rows = Array.isArray(value.rows)
    ? value.rows.filter(isRecord)
    : []

  return {
    sql: value.sql,
    columns: Array.isArray(value.columns)
      ? value.columns.map((column) => String(column))
      : [],
    row_count:
      typeof value.row_count === 'number'
        ? value.row_count
        : rows.length,
    rows,
    truncated: Boolean(value.truncated),
    row_limit:
      typeof value.row_limit === 'number'
        ? value.row_limit
        : null,
    validation: isRecord(value.validation)
      ? value.validation
      : {},
  }
}

function normalizeMessage(value: unknown): ChatMessage | null {
  if (!isRecord(value)) {
    return null
  }

  if (value.role !== 'user' && value.role !== 'assistant') {
    return null
  }

  if (typeof value.id !== 'string' || typeof value.content !== 'string') {
    return null
  }

  const message: ChatMessage = {
    id: value.id,
    role: value.role,
    content: value.content,
    createdAt:
      typeof value.createdAt === 'string'
        ? value.createdAt
        : new Date().toISOString(),
  }

  if (Array.isArray(value.queryRecords)) {
    message.queryRecords = value.queryRecords
      .map(normalizeQueryRecord)
      .filter((record): record is QueryRecord => record !== null)
  }

  if (value.isError === true) {
    message.isError = true
  }

  if (typeof value.retryText === 'string') {
    message.retryText = value.retryText
  }

  if (typeof value.question === 'string') {
    message.question = value.question
  }

  return message
}

function normalizeConversation(value: unknown): Conversation | null {
  if (!isRecord(value) || typeof value.id !== 'string') {
    return null
  }

  const messages = Array.isArray(value.messages)
    ? value.messages
        .map(normalizeMessage)
        .filter((message): message is ChatMessage => message !== null)
    : []

  return {
    id: value.id,
    title:
      typeof value.title === 'string' && value.title.trim()
        ? value.title
        : '新对话',
    createdAt:
      typeof value.createdAt === 'string'
        ? value.createdAt
        : new Date().toISOString(),
    updatedAt:
      typeof value.updatedAt === 'string'
        ? value.updatedAt
        : new Date().toISOString(),
    messages,
  }
}

export function loadConversations(): Conversation[] {
  if (typeof window === 'undefined') {
    return []
  }

  try {
    const raw = window.localStorage.getItem(CONVERSATIONS_KEY)

    if (!raw) {
      return []
    }

    const parsed: unknown = JSON.parse(raw)

    if (!Array.isArray(parsed)) {
      return []
    }

    return parsed
      .map(normalizeConversation)
      .filter(
        (conversation): conversation is Conversation =>
          conversation !== null,
      )
      .slice(0, MAX_LOCAL_CONVERSATIONS)
  } catch {
    return []
  }
}

export function saveConversations(
  conversations: Conversation[],
): void {
  if (typeof window === 'undefined') {
    return
  }

  try {
    window.localStorage.setItem(
      CONVERSATIONS_KEY,
      JSON.stringify(
        conversations.slice(0, MAX_LOCAL_CONVERSATIONS),
      ),
    )
  } catch {
    // localStorage 可能已满或被浏览器禁用，不让 UI 崩溃。
  }
}

export function loadActiveConversationId(): string | null {
  if (typeof window === 'undefined') {
    return null
  }

  try {
    return window.localStorage.getItem(ACTIVE_CONVERSATION_KEY)
  } catch {
    return null
  }
}

export function saveActiveConversationId(
  conversationId: string | null,
): void {
  if (typeof window === 'undefined') {
    return
  }

  try {
    if (conversationId) {
      window.localStorage.setItem(
        ACTIVE_CONVERSATION_KEY,
        conversationId,
      )
    } else {
      window.localStorage.removeItem(ACTIVE_CONVERSATION_KEY)
    }
  } catch {
    // 忽略存储访问异常。
  }
}
