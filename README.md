# Chatbot - Code Flow & Architecture

A Retrieval-Augmented Generation (RAG) chatbot system built with Python backend (FastAPI, LangChain) and Next.js frontend. The system uses vector database for document retrieval and multiple LLM models via OpenRouter API.

---

## System Flow

### 1. User Query Flow

```
User Question
    ↓
Frontend (Next.js) → API Request → /api/rag/query
    ↓
Backend (FastAPI) → main.py receives request
    ↓
rag_chain.py → RAGChatbot.query()
    ↓
    ├─→ Retrieve current date (for context)
    ├─→ Search vector DB for relevant documents
    ├─→ Prepare chat history (last 6 messages)
    ↓
Decision Point: Documents Found?
    ↓
    YES → RAG Mode                    NO → Direct Mode
    ├─→ Use retrieved context        ├─→ Use general knowledge
    ├─→ Apply RAG prompt             ├─→ Apply fallback prompt
    ↓                                ↓
    └──────────→ LLM Call ←──────────┘
                    ↓
         openrouter.py → Council 3-Stage Process
                    ↓
         Stage 1: All 4 models answer independently
                    ↓
         Stage 2: Models rank each other's responses
                    ↓
         Stage 3: Chairman synthesizes final answer
                    ↓
         Update conversation memory
                    ↓
         Return response + metadata
                    ↓
         Frontend displays answer
```

### 2. Document Ingestion Flow

```
Documents (.txt/.pdf)
    ↓
ingest.py → Load documents
    ↓
    ├─→ TextLoader (for .txt files)
    ├─→ PyPDFLoader (for .pdf files)
    ↓
RecursiveCharacterTextSplitter
    ├─→ Chunk size: 500 characters
    ├─→ Overlap: 50 characters
    ↓
Generate embeddings (if configured)
    ├─→ Model: sentence-transformers/all-MiniLM-L6-v2
    ↓
Store in Weaviate Vector DB
    ├─→ Indexed by semantic meaning
    ├─→ Enable similarity search
```

### 3. Conversation Memory Flow

```
Each User Query
    ↓
Chat History Maintained (ChatMessageHistory)
    ├─→ Stores last 6 messages
    ├─→ Format: [User, Assistant, User, Assistant, ...]
    ↓
Context Preparation
    ├─→ Convert messages to string format
    ├─→ Include in prompt to LLM
    ↓
Response Generation
    ↓
Update Memory
    ├─→ Add user question
    ├─→ Add assistant response
    ↓
Optional: Save to disk (storage.py)
    ├─→ JSON format
    ├─→ Location: data/conversations/
```

---

## Models Used

### Primary LLM (via OpenRouter API)
- **openai/gpt-4o** (Default - used in main chatbot)
- Max tokens: 2500

### Council Models (Multi-LLM Feature)
- openai/gpt-5.1
- google/gemini-3-pro-preview (Chairman)
- anthropic/claude-sonnet-4.5
- x-ai/grok-4

### Embedding Model
- sentence-transformers/all-MiniLM-L6-v2

---

## What the Council Does

The **Council** uses 4 different LLM models to answer questions collaboratively. This is now **integrated into the main chatbot flow** - every query automatically uses the council process:

1. **Stage 1**: All 4 models (GPT-5.1, Gemini-3-pro, Claude-sonnet-4.5, Grok-4) answer the question independently

2. **Stage 2**: Each model ranks all responses anonymously (without knowing which model wrote what) to prevent bias

3. **Stage 3**: Chairman model (Gemini) synthesizes the best answer using all responses and rankings

**Status**: ✅ Active in main flow - all chat queries automatically use the 3-stage council process

**Code location**: `backend/council.py` (integrated into `backend/rag_chain.py`)

---

## Key Components

### Backend Files

1. **main.py** - FastAPI server
   - `/api/rag/query` - Main chat endpoint
   - `/api/rag/status` - System health check
   - `/api/rag/clear-memory` - Reset conversation

2. **rag_chain.py** - Core RAG logic
   - `RAGChatbot.query()` - Main processing function
   - Manages prompts, memory, LLM calls
   - Decides between RAG mode and direct mode

3. **openrouter.py** - LLM API client
   - `query_model()` - Single model query
   - `query_models_parallel()` - Parallel queries for council
   - Handles errors, retries, timeouts

4. **weaviate_client.py** - Vector database
   - `similarity_search()` - Find relevant documents

5. **ingest.py** - Document processing
   - Load and chunk documents
   - Generate embeddings
   - Store in vector DB

6. **council.py** - Multi-LLM consensus
   - 3-stage process for complex queries
   - Peer ranking and synthesis

7. **storage.py** - Conversation persistence
   - Save/load chat history
   - JSON storage format