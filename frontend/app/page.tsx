'use client'

import { useState } from 'react'
import ChatInterface from '@/components/ChatInterface'
import Sidebar from '@/components/Sidebar'
import Header from '@/components/Header'

export default function Home() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [currentChatId, setCurrentChatId] = useState<string | null>(null)
  const [refreshTrigger, setRefreshTrigger] = useState(0)

  const handleNewChat = () => {
    setCurrentChatId(null)
    setRefreshTrigger(prev => prev + 1)
  }

  const handleSelectChat = (chatId: string) => {
    setCurrentChatId(chatId)
    setRefreshTrigger(prev => prev + 1)
  }

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-gray-950">
      {/* Sidebar */}
      <Sidebar 
        isOpen={sidebarOpen} 
        onClose={() => setSidebarOpen(false)}
        onNewChat={handleNewChat}
        onSelectChat={handleSelectChat}
        currentChatId={currentChatId}
      />

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <Header onMenuClick={() => setSidebarOpen(!sidebarOpen)} />

        {/* Chat Interface */}
        <main className="flex-1 overflow-hidden">
          <ChatInterface 
            key={refreshTrigger}
            chatId={currentChatId}
            onChatCreated={(id) => setCurrentChatId(id)}
          />
        </main>
      </div>
    </div>
  )
}
