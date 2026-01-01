'use client'

import { useState, useEffect } from 'react'
import { X, MessageSquare, Plus, Trash2, Clock } from 'lucide-react'

interface ChatHistoryItem {
  id: string
  title: string
  timestamp: number
  messageCount: number
}

interface SidebarProps {
  isOpen: boolean
  onClose: () => void
  onNewChat: () => void
  onSelectChat: (chatId: string) => void
  currentChatId: string | null
}

export default function Sidebar({ isOpen, onClose, onNewChat, onSelectChat, currentChatId }: SidebarProps) {
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([])

  useEffect(() => {
    if (isOpen) {
      loadChatHistory()
    }
  }, [isOpen])

  const loadChatHistory = () => {
    const keys = Object.keys(localStorage).filter(key => key.startsWith('chat_'))
    const chats: ChatHistoryItem[] = keys.map(key => {
      const data = JSON.parse(localStorage.getItem(key) || '{}')
      return {
        id: key.replace('chat_', ''),
        title: data.title || 'New Chat',
        timestamp: data.timestamp || Date.now(),
        messageCount: data.messages?.length || 0
      }
    }).sort((a, b) => b.timestamp - a.timestamp)
    
    setChatHistory(chats)
  }

  const handleNewChat = () => {
    onNewChat()
    onClose()
  }

  const handleSelectChat = (chatId: string) => {
    onSelectChat(chatId)
    onClose()
  }

  const handleDeleteChat = (chatId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (confirm('Delete this chat?')) {
      localStorage.removeItem(`chat_${chatId}`)
      loadChatHistory()
      if (currentChatId === chatId) {
        onNewChat()
      }
    }
  }

  const formatTime = (timestamp: number) => {
    const date = new Date(timestamp)
    const now = new Date()
    const diff = now.getTime() - date.getTime()
    const days = Math.floor(diff / (1000 * 60 * 60 * 24))
    
    if (days === 0) return 'Today'
    if (days === 1) return 'Yesterday'
    if (days < 7) return `${days} days ago`
    return date.toLocaleDateString()
  }

  return (
    <>
      {/* Overlay for mobile */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 lg:hidden z-40"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed top-0 left-0 h-full w-80 bg-white dark:bg-gray-900 shadow-2xl transform transition-transform duration-300 ease-in-out z-50 flex flex-col border-r border-gray-200 dark:border-gray-700 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Header */}
        <div className="p-4 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Chat History</h2>
            <button
              onClick={onClose}
              className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition-colors"
            >
              <X className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            </button>
          </div>
          
          {/* New Chat Button */}
          <button
            onClick={handleNewChat}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-primary-500 dark:bg-primary-600 text-white rounded-lg hover:bg-primary-600 dark:hover:bg-primary-700 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span className="font-medium">New Chat</span>
          </button>
        </div>

        {/* Chat List */}
        <div className="flex-1 overflow-y-auto p-4">
          {chatHistory.length === 0 ? (
            <div className="text-center py-8">
              <MessageSquare className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
              <p className="text-sm text-gray-500 dark:text-gray-400">No chat history</p>
              <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">Start a new conversation</p>
            </div>
          ) : (
            <div className="space-y-2">
              {chatHistory.map((chat) => (
                <button
                  key={chat.id}
                  onClick={() => handleSelectChat(chat.id)}
                  className={`w-full text-left p-3 rounded-lg transition-colors group relative ${
                    currentChatId === chat.id
                      ? 'bg-primary-50 dark:bg-primary-900/30 border border-primary-200 dark:border-primary-700'
                      : 'bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 border border-transparent'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <MessageSquare className={`w-4 h-4 flex-shrink-0 ${
                          currentChatId === chat.id ? 'text-primary-600 dark:text-primary-400' : 'text-gray-400 dark:text-gray-500'
                        }`} />
                        <p className={`text-sm font-medium truncate ${
                          currentChatId === chat.id ? 'text-primary-900 dark:text-primary-200' : 'text-gray-900 dark:text-gray-100'
                        }`}>
                          {chat.title}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 text-xs text-gray-500 dark:text-gray-400">
                        <Clock className="w-3 h-3" />
                        <span>{formatTime(chat.timestamp)}</span>
                        <span>•</span>
                        <span>{chat.messageCount} messages</span>
                      </div>
                    </div>
                    <button
                      onClick={(e) => handleDeleteChat(chat.id, e)}
                      className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-100 dark:hover:bg-red-900/50 rounded transition-opacity"
                      title="Delete chat"
                    >
                      <Trash2 className="w-4 h-4 text-red-600 dark:text-red-400" />
                    </button>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-gray-200 dark:border-gray-700">
          <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
            Chats stored locally in your browser
          </p>
        </div>
      </aside>
    </>
  )
}
