'use client'

import { MessageSquare, Sparkles, BookOpen, Zap } from 'lucide-react'

interface WelcomeScreenProps {
  onExampleClick: (question: string) => void
  examples: string[]
}

export default function WelcomeScreen({ onExampleClick, examples }: WelcomeScreenProps) {
  return (
    <div className="max-w-4xl mx-auto py-12">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <div className="inline-flex items-center justify-center w-20 h-20 bg-gradient-to-br from-primary-500 to-primary-600 rounded-2xl mb-6 shadow-lg">
          <MessageSquare className="w-10 h-10 text-white" />
        </div>
        <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-3">
          Welcome to Chatbot
        </h1>
      </div>

      {/* Example Questions */}
      <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-2xl p-8">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
          Try asking...
        </h2>
        <div className="grid sm:grid-cols-2 gap-3">
          {examples.map((example, idx) => (
            <button
              key={idx}
              onClick={() => onExampleClick(example)}
              className="text-left p-4 bg-gray-50 dark:bg-gray-700 hover:bg-primary-50 dark:hover:bg-primary-900/30 border border-gray-200 dark:border-gray-600 hover:border-primary-300 dark:hover:border-primary-700 rounded-xl transition-all group"
            >
              <div className="flex items-start gap-3">
                <MessageSquare className="w-5 h-5 text-gray-400 dark:text-gray-500 group-hover:text-primary-500 dark:group-hover:text-primary-400 flex-shrink-0 mt-0.5" />
                <p className="text-sm text-gray-700 dark:text-gray-200 group-hover:text-primary-700 dark:group-hover:text-primary-300">
                  {example}
                </p>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
