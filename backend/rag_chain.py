"""RAG chain with retrieval, context injection, memory, and LLM fallback."""

import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document

from weaviate_client import get_weaviate_client
from council import stage1_collect_responses, stage2_collect_rankings, stage3_synthesize_final

load_dotenv()

# Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4")
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "4"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))


class WeaviateRetriever(BaseRetriever):
    """Custom retriever for Weaviate vector store."""
    
    weaviate_client: Any
    embeddings: Any
    k: int = TOP_K_RESULTS
    threshold: Optional[float] = SIMILARITY_THRESHOLD
    
    model_config = {'arbitrary_types_allowed': True}
    
    def _get_relevant_documents(self, query: str) -> List[Document]:
        """Retrieve relevant documents for a query."""
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)
        
        # Search Weaviate
        results = self.weaviate_client.similarity_search(
            query_embedding=query_embedding,
            k=self.k,
            threshold=self.threshold
        )
        
        # Convert to LangChain Documents
        documents = []
        for result in results:
            doc = Document(
                page_content=result['content'],
                metadata={
                    'source': result['source'],
                    'chunk_id': result['chunk_id'],
                    'similarity': result['similarity']
                }
            )
            documents.append(doc)
        
        return documents
    
    async def _aget_relevant_documents(self, query: str) -> List[Document]:
        """Async version of retrieval."""
        return self._get_relevant_documents(query)


class RAGChatbot:
    """RAG-powered chatbot with conversation memory and fallback."""
    
    def __init__(self):
        """Initialize the RAG chatbot."""
        # Use OpenRouter for LLM
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        if openrouter_key:
            self.llm = ChatOpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=openrouter_key,
                model="openai/gpt-4o",
                temperature=0.7,
                max_tokens=500  # Reduced to prevent exceeding credits
            )
        else:
            self.llm = ChatOpenAI(
                model=LLM_MODEL,
                temperature=0.7,
                max_tokens=500
            )
        
        # Skip embeddings and retrieval for now
        self.weaviate_client = None
        self.retriever = None
        
        # Initialize conversation memory
        self.chat_history = ChatMessageHistory()
        
        # Create RAG prompt template
        self.rag_prompt = PromptTemplate(
            template="""Today's date: {current_date}

You are a helpful AI assistant with access to a knowledge base. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so and provide a general answer based on your knowledge.

Context from knowledge base:
{context}

Chat History:
{chat_history}

User Question: {question}

Instructions:
- If the context contains relevant information, prioritize it in your answer
- Cite sources when using information from the context
- If the context is not relevant, acknowledge this and provide a helpful answer anyway
- Be conversational and maintain context from previous messages
- IMPORTANT: Today's date is {current_date}. Use this for calculations
- DO NOT say "As of [date]" or "as of my last update" in your response
- When discussing current information, use phrases like "Till date" or "Currently" or simply state the facts naturally
- Answer naturally without explicitly mentioning dates unless specifically asked

Answer:""",
            input_variables=["current_date", "context", "chat_history", "question"]
        )
        
        # Fallback prompt (no context)
        self.fallback_prompt = PromptTemplate(
            template="""Today's date: {current_date}

You are a helpful AI assistant. Answer the user's question based on your general knowledge.

Chat History:
{chat_history}

User Question: {question}

Note: No relevant information was found in the knowledge base, so please provide a helpful answer based on your general knowledge.

IMPORTANT Instructions:
- Today's date is {current_date}. Use this for calculations
- DO NOT say "As of [date]" or "as of my last update" in your response
- When discussing current information, use phrases like "Till date" or "Currently" or simply state the facts naturally
- Answer naturally without explicitly mentioning dates unless specifically asked

Answer:""",
            input_variables=["current_date", "chat_history", "question"]
        )
    
    def query(self, question: str, use_memory: bool = True) -> Dict[str, Any]:
        """
        Query the RAG system with fallback logic.
        
        Args:
            question: User's question
            use_memory: Whether to use conversation memory
            
        Returns:
            Dict with answer, sources, and metadata
        """
        # Get current date dynamically
        from datetime import datetime
        current_date = datetime.now().strftime("%B %d, %Y")
        
        # Retrieve relevant documents (skip if no retriever configured)
        retrieved_docs = []
        if self.retriever:
            retrieved_docs = self.retriever.get_relevant_documents(question)
        
        # Check if we have high-quality document matches (similarity >= 0.75)
        # If yes, return directly from documents without using LLM (saves tokens)
        if retrieved_docs and len(retrieved_docs) > 0:
            # Check similarity score
            best_similarity = retrieved_docs[0].metadata.get('similarity', 0)
            
            if best_similarity >= 0.75:
                # High confidence match - return document content directly
                answer = "Based on the knowledge base:\n\n"
                answer += "\n\n".join([
                    f"{doc.page_content}"
                    for doc in retrieved_docs[:2]  # Top 2 most relevant
                ])
                
                sources = [
                    {
                        'source': doc.metadata['source'],
                        'similarity': doc.metadata.get('similarity', 0),
                        'content_preview': doc.page_content[:200] + "..."
                    }
                    for doc in retrieved_docs
                ]
                
                # Update memory
                if use_memory:
                    from langchain_core.messages import HumanMessage, AIMessage
                    self.chat_history.add_message(HumanMessage(content=question))
                    self.chat_history.add_message(AIMessage(content=answer))
                
                return {
                    'answer': answer,
                    'mode': 'rag (direct from docs)',
                    'sources': sources,
                    'num_sources': len(sources),
                    'has_context': True
                }
        
        # Prepare chat history
        chat_history = ""
        if use_memory and self.chat_history.messages:
            chat_history = "\n".join([
                f"{msg.type}: {msg.content}"
                for msg in self.chat_history.messages[-6:]  # Last 3 turns
            ])
        
        # No high-quality document match - use Council for better answer
        # Prepare context if we have some documents (even with lower similarity)
        if retrieved_docs:
            context = "\n\n".join([
                f"[Source: {doc.metadata['source']}]\n{doc.page_content}"
                for doc in retrieved_docs
            ])
            
            prompt = self.rag_prompt.format(
                current_date=current_date,
                context=context,
                chat_history=chat_history,
                question=question
            )
            
            mode = "rag"
            sources = [
                {
                    'source': doc.metadata['source'],
                    'similarity': doc.metadata.get('similarity', 0),
                    'content_preview': doc.page_content[:200] + "..."
                }
                for doc in retrieved_docs
            ]
        else:
            # No documents at all - direct question
            prompt = self.fallback_prompt.format(
                current_date=current_date,
                chat_history=chat_history,
                question=question
            )
            
            mode = "direct"
            sources = []
        
        # Generate answer using Council (3-stage process) - only if no direct doc match
        try:
            # Create the full prompt with context for all council models
            full_question = prompt
            
            # If no documents found, just use single LLM (council is too expensive for free tier)
            if not retrieved_docs or len(sources) == 0:
                # Use single model fallback to save tokens
                response = self.llm.invoke(prompt)
                answer = response.content
            else:
                # Have some documents but not high confidence - use single LLM with context
                response = self.llm.invoke(prompt)
                answer = response.content
            
            # Update memory if requested
            if use_memory:
                from langchain_core.messages import HumanMessage, AIMessage
                self.chat_history.add_message(HumanMessage(content=question))
                self.chat_history.add_message(AIMessage(content=answer))
            
            return {
                'answer': answer,
                'mode': mode,
                'sources': sources,
                'num_sources': len(sources),
                'has_context': len(sources) > 0
            }
            
        except Exception as e:
            return {
                'answer': f"Error generating response: {str(e)}",
                'mode': 'error',
                'sources': [],
                'num_sources': 0,
                'has_context': False
            }
    
    def clear_memory(self):
        """Clear conversation memory."""
        self.chat_history.clear()
    
    def get_memory_summary(self) -> str:
        """Get a summary of the conversation history."""
        if not self.chat_history.messages:
            return "No conversation history"
        
        return f"Conversation history: {len(self.chat_history.messages)} messages"


def create_rag_chatbot() -> RAGChatbot:
    """Factory function to create a RAG chatbot instance."""
    return RAGChatbot()


# Example usage
if __name__ == "__main__":
    # Create chatbot
    chatbot = create_rag_chatbot()
    
    # Example queries
    test_queries = [
        "What is this knowledge base about?",
        "Can you summarize the main topics?",
        "What's the weather like today?"  # Should trigger fallback
    ]
    
    print("\n" + "="*60)
    print("RAG CHATBOT TEST")
    print("="*60 + "\n")
    
    for query in test_queries:
        print(f"Q: {query}")
        result = chatbot.query(query)
        print(f"Mode: {result['mode']}")
        print(f"Answer: {result['answer']}")
        if result['sources']:
            print(f"Sources: {result['num_sources']} documents")
        print("\n" + "-"*60 + "\n")
