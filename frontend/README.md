# Chatbot - Frontend

Modern, responsive web interface for the Chatbot built with Next.js 14, TypeScript, and Tailwind CSS.

## 🎨 Features

- **Modern UI**: Clean, responsive design that works on all devices
- **Real-time Chat**: Interactive chat interface with typing indicators
- **Smart Responses**: Visual distinction between knowledge-based and general responses
- **Source Citations**: See which documents were used to answer your questions
- **System Status**: Monitor document count, models, and memory status
- **Markdown Support**: Rich text formatting in responses
- **Error Handling**: Graceful error messages and recovery

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm
- Backend API running at http://localhost:8001

### Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Copy environment file
copy .env.local.example .env.local

# Start development server
npm run dev
```

The application will be available at http://localhost:3000

## 📦 Scripts

```bash
# Development server
npm run dev

# Production build
npm run build

# Start production server
npm start

# Lint code
npm run lint
```

## 🏗️ Project Structure

```
frontend/
├── app/
│   ├── globals.css          # Global styles
│   ├── layout.tsx           # Root layout
│   └── page.tsx             # Home page
├── components/
│   ├── ChatInterface.tsx    # Main chat component
│   ├── Header.tsx           # Top navigation
│   ├── MessageBubble.tsx    # Individual message display
│   ├── Sidebar.tsx          # System info sidebar
│   └── WelcomeScreen.tsx    # Initial landing screen
├── lib/
│   └── api.ts               # API client for backend
├── public/                  # Static assets
├── next.config.js           # Next.js configuration
├── tailwind.config.js       # Tailwind CSS configuration
├── tsconfig.json            # TypeScript configuration
└── package.json             # Dependencies
```

## 🎨 UI Components

### ChatInterface
- Main chat area with message history
- Input field with auto-resize
- Loading states and error handling
- Example questions for quick start

### MessageBubble
- User messages (right-aligned, blue)
- Assistant messages (left-aligned, white)
- Mode indicators (Knowledge Base / General / Error)
- Source citations with relevance scores
- Markdown rendering for rich content

### Sidebar
- Real-time system status
- Document count display
- Active models information
- Memory management
- Action buttons (Clear Memory)

### WelcomeScreen
- Feature highlights
- Example questions
- Getting started guide

## 🔧 Configuration

### Environment Variables

Create `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8001
```

### Tailwind Customization

Edit `tailwind.config.js` to customize:
- Colors and themes
- Typography styles
- Component variants
- Responsive breakpoints

## 🎯 Usage

### Basic Chat

1. **Start a conversation**: Type your question in the input field
2. **Send message**: Press Enter or click the send button
3. **View response**: See the AI's answer with source information
4. **Continue chatting**: Context is maintained across messages

### Understanding Responses

**Knowledge Base Mode (Green)**
- Answer is based on your documents
- Shows source files and relevance scores
- Click sources to see more details

**General Knowledge Mode (Yellow)**
- No relevant documents found
- AI uses general knowledge
- Still provides helpful answers

**Error Mode (Red)**
- Connection or processing error
- Check backend server status
- Retry your question

### Managing Conversations

- **Clear Memory**: Reset conversation context (Sidebar → Actions)
- **New Session**: Refresh the page for a fresh start
- **View Status**: Check system info in the sidebar

## 🎨 Customization

### Theme Colors

Edit `tailwind.config.js`:

```javascript
theme: {
  extend: {
    colors: {
      primary: {
        500: '#your-color',
        // ...
      }
    }
  }
}
```

### Message Styling

Edit `app/globals.css`:

```css
.message-user {
  @apply bg-your-color text-white rounded-2xl;
}
```

### API Endpoint

Edit `next.config.js`:

```javascript
env: {
  NEXT_PUBLIC_API_URL: 'https://your-api-domain.com',
}
```

## 📱 Responsive Design

The interface is fully responsive:

- **Desktop**: Full sidebar + chat interface
- **Tablet**: Collapsible sidebar with overlay
- **Mobile**: Hamburger menu for sidebar access

## 🔒 Security

- API calls from client-side only
- No sensitive data in frontend
- CORS configured in backend
- Environment variables for configuration

## 🐛 Troubleshooting

### "Failed to fetch" Error

**Problem**: Cannot connect to backend API

**Solutions**:
1. Ensure backend is running: `cd backend && python main.py`
2. Check API URL in `.env.local`
3. Verify CORS settings in backend

### TypeScript Errors

**Problem**: Type checking failures

**Solutions**:
```bash
# Clear Next.js cache
rm -rf .next

# Reinstall dependencies
rm -rf node_modules package-lock.json
npm install
```

### Styling Issues

**Problem**: Tailwind classes not working

**Solutions**:
```bash
# Rebuild CSS
npm run build

# Check Tailwind config
# Verify purge/content paths
```

## 🚀 Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Set environment variables in Vercel dashboard
```

### Docker

```dockerfile
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:18-alpine AS runner
WORKDIR /app
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json
EXPOSE 3000
CMD ["npm", "start"]
```

### Static Export

```bash
# Build for static hosting
npm run build

# Deploy the 'out' directory
```

## 📊 Performance

- **Code Splitting**: Automatic with Next.js
- **Image Optimization**: Built-in Next.js optimization
- **CSS Purging**: Unused styles removed in production
- **Fast Refresh**: Hot reload in development

## 🎓 Learning Resources

- [Next.js Documentation](https://nextjs.org/docs)
- [React Documentation](https://react.dev)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [TypeScript Handbook](https://www.typescriptlang.org/docs)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

This project is part of the RAG AI Assistant and follows the same license.

## 🆘 Support

- Check backend is running: `http://localhost:8001/docs`
- View browser console for errors
- Check Network tab for API calls
- Verify environment variables

---

**Built with ❤️ using Next.js, TypeScript, and Tailwind CSS**
