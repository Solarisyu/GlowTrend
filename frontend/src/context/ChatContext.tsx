import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import type { ReactNode } from 'react'
import { ApiError, sendChatMessage } from '../services/api'
import {
  createUuid,
  loadActiveConversationId,
  loadConversations,
  MAX_LOCAL_CONVERSATIONS,
  saveActiveConversationId,
  saveConversations,
} from '../services/storage'
import type {
  ChatMessage,
  Conversation,
} from '../types/chat'
import { buildConversationTitle } from '../utils/format'

interface ChatStoreState {
  conversations: Conversation[]
  activeConversationId: string | null
}

interface ChatContextValue {
  conversations: Conversation[]
  activeConversationId: string | null
  activeConversation: Conversation | null
  isSending: boolean
  sendMessage: (text: string) => Promise<void>
  retryMessage: (messageId: string) => Promise<void>
  startNewConversation: () => void
  selectConversation: (conversationId: string) => void
  deleteConversation: (conversationId: string) => void
  clearHistory: () => void
}

const ChatContext = createContext<ChatContextValue | null>(null)

function loadInitialState(): ChatStoreState {
  const conversations = loadConversations()
  const storedActiveId = loadActiveConversationId()

  const activeConversationId =
    storedActiveId &&
    conversations.some(
      (conversation) => conversation.id === storedActiveId,
    )
      ? storedActiveId
      : conversations[0]?.id ?? null

  return {
    conversations,
    activeConversationId,
  }
}

function getFriendlyErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message
  }

  return '请求失败，请检查后端服务后重试。'
}

export function ChatProvider({ children }: { children: ReactNode }) {
  const [store, setStore] = useState<ChatStoreState>(
    loadInitialState,
  )
  const [isSending, setIsSending] = useState(false)
  const sendingRef = useRef(false)

  useEffect(() => {
    saveConversations(store.conversations)
  }, [store.conversations])

  useEffect(() => {
    saveActiveConversationId(store.activeConversationId)
  }, [store.activeConversationId])

  const appendMessage = useCallback(
    (
      conversationId: string,
      message: ChatMessage,
    ) => {
      setStore((previous) => {
        if (
          !previous.conversations.some(
            (conversation) =>
              conversation.id === conversationId,
          )
        ) {
          return previous
        }

        return {
          ...previous,
          conversations: previous.conversations.map(
            (conversation) =>
              conversation.id === conversationId
                ? {
                    ...conversation,
                    messages: [
                      ...conversation.messages,
                      message,
                    ],
                    updatedAt: message.createdAt,
                  }
                : conversation,
          ),
        }
      })
    },
    [],
  )

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim()

      if (!trimmed || sendingRef.current) {
        return
      }

      const existingConversation = store.conversations.find(
        (conversation) =>
          conversation.id === store.activeConversationId,
      )
      const conversationId =
        existingConversation?.id ?? createUuid()
      const now = new Date().toISOString()

      const userMessage: ChatMessage = {
        id: createUuid(),
        role: 'user',
        content: trimmed,
        createdAt: now,
        question: trimmed,
      }

      setStore((previous) => {
        let conversations = previous.conversations
        let conversation = conversations.find(
          (item) => item.id === conversationId,
        )

        if (!conversation) {
          conversation = {
            id: conversationId,
            title: buildConversationTitle(trimmed),
            createdAt: now,
            updatedAt: now,
            messages: [],
          }
          conversations = [
            conversation,
            ...conversations,
          ].slice(0, MAX_LOCAL_CONVERSATIONS)
        }

        const updatedConversation: Conversation = {
          ...conversation,
          title:
            conversation.messages.length === 0
              ? buildConversationTitle(trimmed)
              : conversation.title,
          messages: [
            ...conversation.messages,
            userMessage,
          ],
          updatedAt: now,
        }

        return {
          conversations: conversations.map((item) =>
            item.id === conversationId
              ? updatedConversation
              : item,
          ),
          activeConversationId: conversationId,
        }
      })

      sendingRef.current = true
      setIsSending(true)

      try {
        const response = await sendChatMessage(
          trimmed,
          conversationId,
        )

        appendMessage(conversationId, {
          id: createUuid(),
          role: 'assistant',
          content: response.answer,
          createdAt: new Date().toISOString(),
          queryRecords: response.query_records,
          question: trimmed,
        })
      } catch (error) {
        appendMessage(conversationId, {
          id: createUuid(),
          role: 'assistant',
          content: getFriendlyErrorMessage(error),
          createdAt: new Date().toISOString(),
          isError: true,
          retryText: trimmed,
          question: trimmed,
        })
      } finally {
        sendingRef.current = false
        setIsSending(false)
      }
    },
    [
      appendMessage,
      store.activeConversationId,
      store.conversations,
    ],
  )

  const retryMessage = useCallback(
    async (messageId: string) => {
      if (sendingRef.current) {
        return
      }

      let targetConversation: Conversation | undefined
      let retryText: string | undefined

      for (const conversation of store.conversations) {
        const errorMessage = conversation.messages.find(
          (message) =>
            message.id === messageId && message.isError,
        )

        if (errorMessage?.retryText) {
          targetConversation = conversation
          retryText = errorMessage.retryText
          break
        }
      }

      if (!targetConversation || !retryText) {
        return
      }

      const conversationId = targetConversation.id
      const retryMessageText = retryText

      setStore((previous) => ({
        ...previous,
        conversations: previous.conversations.map(
          (conversation) =>
            conversation.id === conversationId
              ? {
                  ...conversation,
                  messages: conversation.messages.filter(
                    (message) => message.id !== messageId,
                  ),
                }
              : conversation,
        ),
      }))

      sendingRef.current = true
      setIsSending(true)

      try {
        const response = await sendChatMessage(
          retryMessageText,
          conversationId,
        )

        appendMessage(conversationId, {
          id: createUuid(),
          role: 'assistant',
          content: response.answer,
          createdAt: new Date().toISOString(),
          queryRecords: response.query_records,
          question: retryMessageText,
        })
      } catch (error) {
        appendMessage(conversationId, {
          id: createUuid(),
          role: 'assistant',
          content: getFriendlyErrorMessage(error),
          createdAt: new Date().toISOString(),
          isError: true,
          retryText: retryMessageText,
          question: retryMessageText,
        })
      } finally {
        sendingRef.current = false
        setIsSending(false)
      }
    },
    [appendMessage, store.conversations],
  )

  const startNewConversation = useCallback(() => {
    if (sendingRef.current) {
      return
    }

    const activeConversation = store.conversations.find(
      (conversation) =>
        conversation.id === store.activeConversationId,
    )

    if (activeConversation?.messages.length === 0) {
      return
    }

    const now = new Date().toISOString()
    const conversation: Conversation = {
      id: createUuid(),
      title: '新对话',
      createdAt: now,
      updatedAt: now,
      messages: [],
    }

    setStore((previous) => ({
      conversations: [
        conversation,
        ...previous.conversations,
      ].slice(0, MAX_LOCAL_CONVERSATIONS),
      activeConversationId: conversation.id,
    }))
  }, [store.activeConversationId, store.conversations])

  const selectConversation = useCallback(
    (conversationId: string) => {
      setStore((previous) => {
        if (
          !previous.conversations.some(
            (conversation) =>
              conversation.id === conversationId,
          )
        ) {
          return previous
        }

        return {
          ...previous,
          activeConversationId: conversationId,
        }
      })
    },
    [],
  )

  const deleteConversation = useCallback(
    (conversationId: string) => {
      setStore((previous) => {
        const conversations =
          previous.conversations.filter(
            (conversation) =>
              conversation.id !== conversationId,
          )
        const activeConversationId =
          previous.activeConversationId === conversationId
            ? conversations[0]?.id ?? null
            : previous.activeConversationId

        return {
          conversations,
          activeConversationId,
        }
      })
    },
    [],
  )

  const clearHistory = useCallback(() => {
    setStore({
      conversations: [],
      activeConversationId: null,
    })
  }, [])

  const activeConversation = useMemo(
    () =>
      store.conversations.find(
        (conversation) =>
          conversation.id === store.activeConversationId,
      ) ?? null,
    [
      store.activeConversationId,
      store.conversations,
    ],
  )

  const value = useMemo<ChatContextValue>(
    () => ({
      conversations: store.conversations,
      activeConversationId: store.activeConversationId,
      activeConversation,
      isSending,
      sendMessage,
      retryMessage,
      startNewConversation,
      selectConversation,
      deleteConversation,
      clearHistory,
    }),
    [
      activeConversation,
      clearHistory,
      deleteConversation,
      isSending,
      retryMessage,
      selectConversation,
      sendMessage,
      startNewConversation,
      store.activeConversationId,
      store.conversations,
    ],
  )

  return (
    <ChatContext.Provider value={value}>
      {children}
    </ChatContext.Provider>
  )
}

export function useChatStore(): ChatContextValue {
  const context = useContext(ChatContext)

  if (!context) {
    throw new Error(
      'useChatStore 必须在 ChatProvider 内使用。',
    )
  }

  return context
}
