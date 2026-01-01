"""FastAPI backend for LLM Council and RAG System."""

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import uuid
import json
import asyncio

from storage import (
    list_conversations,
    create_conversation,
    get_conversation,
    add_user_message,
    add_assistant_message,
    update_conversation_title
)
from council import (
    run_full_council,
    generate_conversation_title,
    stage1_collect_responses,
    stage2_collect_rankings,
    stage3_synthesize_final,
    calculate_aggregate_rankings
)
from rag_chain import create_rag_chatbot

app = FastAPI(title="LLM Council & RAG API")

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG chatbot
rag_chatbot = None


@app.on_event("startup")
async def startup_event():
    """Initialize RAG chatbot on startup."""
    global rag_chatbot
    try:
        rag_chatbot = create_rag_chatbot()
        print("✓ RAG chatbot initialized")
    except Exception as e:
        print(f"✗ Failed to initialize RAG chatbot: {e}")


# ========== PYDANTIC MODELS ==========

class CreateConversationRequest(BaseModel):
    """Request to create a new conversation."""
    pass


class SendMessageRequest(BaseModel):
    """Request to send a message in a conversation."""
    content: str


class RAGQueryRequest(BaseModel):
    """Request to query the RAG system."""
    question: str
    use_memory: bool = True


class RAGQueryResponse(BaseModel):
    """Response from RAG system."""
    answer: str
    mode: str
    sources: List[Dict[str, Any]]
    num_sources: int
    has_context: bool


class ConversationMetadata(BaseModel):
    """Conversation metadata for list view."""
    id: str
    created_at: str
    title: str
    message_count: int


class Conversation(BaseModel):
    """Full conversation with all messages."""
    id: str
    created_at: str
    title: str
    messages: List[Dict[str, Any]]


# ========== HEALTH CHECK ==========

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "LLM Council & RAG API",
        "endpoints": {
            "council": "/api/conversations",
            "rag": "/api/rag"
        }
    }


# ========== RAG ENDPOINTS ==========

@app.post("/api/rag/query", response_model=RAGQueryResponse)
async def query_rag(request: RAGQueryRequest):
    """
    Query the RAG system.
    
    Args:
        request: RAG query request with question and memory settings
        
    Returns:
        RAG response with answer, sources, and metadata
    """
    if rag_chatbot is None:
        raise HTTPException(status_code=503, detail="RAG system not initialized")
    
    try:
        result = rag_chatbot.query(
            question=request.question,
            use_memory=request.use_memory
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error querying RAG: {str(e)}")


@app.post("/api/rag/clear-memory")
async def clear_rag_memory():
    """Clear the RAG conversation memory."""
    if rag_chatbot is None:
        raise HTTPException(status_code=503, detail="RAG system not initialized")
    
    try:
        rag_chatbot.clear_memory()
        return {"status": "ok", "message": "Memory cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing memory: {str(e)}")


@app.get("/api/rag/status")
async def get_rag_status():
    """Get RAG system status."""
    if rag_chatbot is None:
        raise HTTPException(status_code=503, detail="RAG system not initialized")
    
    try:
        doc_count = 0
        if rag_chatbot.weaviate_client:
            doc_count = rag_chatbot.weaviate_client.get_collection_count()
        
        memory_summary = rag_chatbot.get_memory_summary()
        
        return {
            "status": "ok",
            "documents_count": doc_count,
            "memory_summary": memory_summary,
            "llm_model": os.getenv("LLM_MODEL", "openai/gpt-4o"),
            "embedding_model": os.getenv("EMBEDDING_MODEL", "none")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting status: {str(e)}")


# ========== LLM COUNCIL ENDPOINTS ==========

@app.get("/api/conversations", response_model=List[ConversationMetadata])
async def list_all_conversations():
    """List all conversations (metadata only)."""
    return list_conversations()


@app.post("/api/conversations", response_model=Conversation)
async def create_new_conversation(request: CreateConversationRequest):
    """Create a new conversation."""
    conversation_id = str(uuid.uuid4())
    conversation = create_conversation(conversation_id)
    return conversation


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_single_conversation(conversation_id: str):
    """Get a specific conversation with all its messages."""
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.post("/api/conversations/{conversation_id}/message")
async def send_council_message(conversation_id: str, request: SendMessageRequest):
    """
    Send a message and run the 3-stage council process.
    Returns the complete response with all stages.
    """
    # Check if conversation exists
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Check if this is the first message
    is_first_message = len(conversation["messages"]) == 0

    # Add user message
    add_user_message(conversation_id, request.content)

    # If this is the first message, generate a title
    if is_first_message:
        title = await generate_conversation_title(request.content)
        update_conversation_title(conversation_id, title)

    # Run the 3-stage council process
    stage1_results, stage2_results, stage3_result, metadata = await run_full_council(
        request.content
    )

    # Add assistant message with all stages
    add_assistant_message(
        conversation_id,
        stage1_results,
        stage2_results,
        stage3_result
    )

    # Return the complete response with metadata
    return {
        "stage1": stage1_results,
        "stage2": stage2_results,
        "stage3": stage3_result,
        "metadata": metadata
    }


@app.post("/api/conversations/{conversation_id}/message/stream")
async def send_council_message_stream(conversation_id: str, request: SendMessageRequest):
    """
    Send a message and stream the 3-stage council process.
    Returns Server-Sent Events as each stage completes.
    """
    # Check if conversation exists
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Check if this is the first message
    is_first_message = len(conversation["messages"]) == 0

    async def event_generator():
        try:
            # Add user message
            add_user_message(conversation_id, request.content)

            # Start title generation in parallel (don't await yet)
            title_task = None
            if is_first_message:
                title_task = asyncio.create_task(generate_conversation_title(request.content))

            # Stage 1: Collect responses
            yield f"data: {json.dumps({'type': 'stage1_start'})}\n\n"
            stage1_results = await stage1_collect_responses(request.content)
            yield f"data: {json.dumps({'type': 'stage1_complete', 'data': stage1_results})}\n\n"

            # Stage 2: Collect rankings
            yield f"data: {json.dumps({'type': 'stage2_start'})}\n\n"
            stage2_results, label_to_model = await stage2_collect_rankings(request.content, stage1_results)
            aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)
            yield f"data: {json.dumps({'type': 'stage2_complete', 'data': stage2_results, 'metadata': {'label_to_model': label_to_model, 'aggregate_rankings': aggregate_rankings}})}\n\n"

            # Stage 3: Synthesize final answer
            yield f"data: {json.dumps({'type': 'stage3_start'})}\n\n"
            stage3_result = await stage3_synthesize_final(request.content, stage1_results, stage2_results)
            yield f"data: {json.dumps({'type': 'stage3_complete', 'data': stage3_result})}\n\n"

            # Wait for title generation if it was started
            if title_task:
                title = await title_task
                update_conversation_title(conversation_id, title)
                yield f"data: {json.dumps({'type': 'title_complete', 'data': {'title': title}})}\n\n"

            # Save complete assistant message
            add_assistant_message(
                conversation_id,
                stage1_results,
                stage2_results,
                stage3_result
            )

            # Send completion event
            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            # Send error event
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
