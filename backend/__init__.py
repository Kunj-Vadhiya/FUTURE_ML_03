"""
RAG AI Assistant - Backend Package

A production-ready Retrieval-Augmented Generation system combining
local knowledge base with LLM capabilities.
"""

__version__ = "1.0.0"
__author__ = "RAG AI Team"

# Core components
from .weaviate_client import WeaviateClient, get_weaviate_client
from .rag_chain import RAGChatbot, create_rag_chatbot
from .ingest import DocumentIngestionPipeline

# API and Storage
from .main import app
from .storage import (
    create_conversation,
    get_conversation,
    list_conversations,
    add_user_message,
    add_assistant_message,
)

# Council system
from .council import run_full_council, generate_conversation_title

__all__ = [
    # Client
    "WeaviateClient",
    "get_weaviate_client",
    # RAG
    "RAGChatbot",
    "create_rag_chatbot",
    # Ingestion
    "DocumentIngestionPipeline",
    # API
    "app",
    # Storage
    "create_conversation",
    "get_conversation",
    "list_conversations",
    "add_user_message",
    "add_assistant_message",
    # Council
    "run_full_council",
    "generate_conversation_title",
]
