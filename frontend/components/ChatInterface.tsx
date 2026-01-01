'use client'

import { useState, useRef, useEffect } from 'react'
import { Send, Loader2, AlertCircle } from 'lucide-react'
import { apiClient, Message } from '@/lib/api'
import MessageBubble from './MessageBubble'
import WelcomeScreen from './WelcomeScreen'

interface ChatInterfaceProps {
  chatId: string | null
  onChatCreated: (id: string) => void
}

export default function ChatInterface({ chatId, onChatCreated }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [currentChatId, setCurrentChatId] = useState<string | null>(chatId)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Load chat when chatId changes
  useEffect(() => {
    if (chatId) {
      loadChat(chatId)
      setCurrentChatId(chatId)
    } else {
      setMessages([])
      setCurrentChatId(null)
    }
  }, [chatId])

  const loadChat = (id: string) => {
    const chatData = localStorage.getItem(`chat_${id}`)
    if (chatData) {
      const data = JSON.parse(chatData)
      setMessages(data.messages || [])
    }
  }

  const saveChat = (msgs: Message[], id?: string) => {
    const chatIdToUse = id || currentChatId || Date.now().toString()
    
    // Generate title from first message if it's a new chat
    let title = 'New Chat'
    if (msgs.length > 0) {
      const firstUserMsg = msgs.find(m => m.role === 'user')
      if (firstUserMsg) {
        title = firstUserMsg.content.slice(0, 50) + (firstUserMsg.content.length > 50 ? '...' : '')
      }
    }

    const chatData = {
      id: chatIdToUse,
      title,
      messages: msgs,
      timestamp: Date.now()
    }

    localStorage.setItem(`chat_${chatIdToUse}`, JSON.stringify(chatData))
    
    if (!currentChatId) {
      setCurrentChatId(chatIdToUse)
      onChatCreated(chatIdToUse)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || loading) return

    const userMessage: Message = {
      role: 'user',
      content: input.trim(),
      timestamp: new Date().toISOString(),
    }

    const newMessages = [...messages, userMessage]
    setMessages(newMessages)
    setInput('')
    setLoading(true)
    setError(null)

    // Reset textarea height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }

    try {
      const response = await apiClient.queryRAG(userMessage.content, true)
      
      const assistantMessage: Message = {
        role: 'assistant',
        content: response.answer,
        mode: response.mode,
        sources: response.sources,
        timestamp: new Date().toISOString(),
      }

      const finalMessages = [...newMessages, assistantMessage]
      setMessages(finalMessages)
      saveChat(finalMessages)
    } catch (err: any) {
      setError(err.message || 'Failed to get response')
      
      // Add error message
      const errorMessage: Message = {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please make sure the backend server is running at http://localhost:8002',
        mode: 'error',
        timestamp: new Date().toISOString(),
      }
      const finalMessages = [...newMessages, errorMessage]
      setMessages(finalMessages)
      saveChat(finalMessages)
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
    
    // Auto-resize textarea
    e.target.style.height = 'auto'
    e.target.style.height = `${Math.min(e.target.scrollHeight, 200)}px`
  }

  const exampleQuestions = [
    "What is Python?",
    "Explain supervised learning",
    "How does RAG work?",
    "What are vector databases?",
  ]

  const handleExampleClick = (question: string) => {
    setInput(question)
    textareaRef.current?.focus()
  }

  return (
    <div className="flex flex-col h-full">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {messages.length === 0 ? (
          <WelcomeScreen
            onExampleClick={handleExampleClick}
            examples={exampleQuestions}
          />
        ) : (
          <div className="max-w-4xl mx-auto space-y-6">
            {messages.map((message, index) => (
              <MessageBubble key={index} message={message} />
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="message-assistant px-4 py-3 max-w-[80%]">
                  <div className="flex items-center gap-2">
                    <div className="flex gap-1">
                      <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full loading-dot"></div>
                    </div>
                    <span className="text-sm text-gray-500">Thinking...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Error Banner */}
      {error && (
        <div className="px-4 py-2 bg-red-50 dark:bg-red-900/20 border-t border-red-200 dark:border-red-800">
          <div className="max-w-4xl mx-auto flex items-center gap-2 text-red-800 dark:text-red-200">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        </div>
      )}

      {/* Input Area */}
      <div className="border-t border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 px-4 py-4">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="flex items-center gap-2">
            <div className="flex-1 relative">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question... (Shift + Enter for new line)"
                className="w-full px-4 py-3 pr-12 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 rounded-2xl focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
                rows={1}
                disabled={loading}
                style={{ maxHeight: '200px' }}
              />
            </div>
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="p-3 bg-primary-500 dark:bg-primary-600 text-white rounded-2xl hover:bg-primary-600 dark:hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex-shrink-0 self-end mb-0.5"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Send className="w-5 h-5" />
              )}
            </button>
          </div>
          
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-2 text-center">
            Press Enter to send • Shift + Enter for new line
          </p>
        </form>
      </div>
    </div>
  )
}
