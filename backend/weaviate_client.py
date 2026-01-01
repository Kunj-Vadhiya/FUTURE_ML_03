"""Weaviate client setup and vector store configuration."""

import os
import weaviate
from weaviate.classes.config import Configure, Property, DataType
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

# Weaviate configuration
WEAVIATE_URL = os.getenv("WEAVIATE_URL", "http://localhost:8080")
COLLECTION_NAME = "DocumentChunks"


class WeaviateClient:
    """Manages connection to Weaviate and vector operations."""
    
    def __init__(self):
        """Initialize Weaviate client."""
        self.client = None
        self.collection = None
        
    def connect(self) -> bool:
        """
        Connect to Weaviate instance.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.client = weaviate.connect_to_local(
                host=WEAVIATE_URL.replace("http://", "").replace("https://", "").split(":")[0],
                port=int(WEAVIATE_URL.split(":")[-1]) if ":" in WEAVIATE_URL else 8080,
            )
            
            # Check if connected
            if self.client.is_ready():
                print(f"✓ Connected to Weaviate at {WEAVIATE_URL}")
                self._setup_schema()
                return True
            else:
                print("✗ Weaviate is not ready")
                return False
                
        except Exception as e:
            print(f"✗ Failed to connect to Weaviate: {e}")
            return False
    
    def _setup_schema(self):
        """Create or update the document collection schema."""
        try:
            # Check if collection exists
            if self.client.collections.exists(COLLECTION_NAME):
                print(f"✓ Collection '{COLLECTION_NAME}' already exists")
                self.collection = self.client.collections.get(COLLECTION_NAME)
                return  # Early return after getting existing collection
            else:
                # Create new collection with schema
                self.collection = self.client.collections.create(
                    name=COLLECTION_NAME,
                    description="Document chunks for RAG retrieval",
                    properties=[
                        Property(
                            name="content",
                            data_type=DataType.TEXT,
                            description="The text content of the document chunk"
                        ),
                        Property(
                            name="source",
                            data_type=DataType.TEXT,
                            description="Source file name or path"
                        ),
                        Property(
                            name="chunk_id",
                            data_type=DataType.INT,
                            description="Chunk index in the source document"
                        ),
                        Property(
                            name="metadata",
                            data_type=DataType.TEXT,
                            description="JSON-encoded metadata"
                        ),
                    ],
                    # No vectorizer - we provide embeddings externally
                    vectorizer_config=Configure.Vectorizer.none(),
                )
                print(f"✓ Created collection '{COLLECTION_NAME}'")
                
        except Exception as e:
            print(f"✗ Error setting up schema: {e}")
            raise
    
    def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Add documents with embeddings to Weaviate.
        
        Args:
            texts: List of text chunks
            embeddings: List of embedding vectors
            metadatas: List of metadata dicts
            
        Returns:
            List of document UUIDs
        """
        if not self.collection:
            raise ValueError("Collection not initialized. Call connect() first.")
        
        uuids = []
        
        try:
            with self.collection.batch.dynamic() as batch:
                for i, (text, embedding, metadata) in enumerate(zip(texts, embeddings, metadatas)):
                    # Prepare properties
                    properties = {
                        "content": text,
                        "source": metadata.get("source", "unknown"),
                        "chunk_id": metadata.get("chunk_id", i),
                        "metadata": str(metadata),
                    }
                    
                    # Add to batch with vector
                    uuid = batch.add_object(
                        properties=properties,
                        vector=embedding
                    )
                    uuids.append(uuid)
            
            print(f"✓ Added {len(texts)} documents to Weaviate")
            return uuids
            
        except Exception as e:
            print(f"✗ Error adding documents: {e}")
            raise
    
    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 4,
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents using vector similarity.
        
        Args:
            query_embedding: Query vector
            k: Number of results to return
            threshold: Optional similarity threshold (0-1)
            
        Returns:
            List of matching documents with content and metadata
        """
        if not self.collection:
            raise ValueError("Collection not initialized. Call connect() first.")
        
        try:
            # Perform vector search
            response = self.collection.query.near_vector(
                near_vector=query_embedding,
                limit=k,
                return_metadata=['distance']
            )
            
            results = []
            for obj in response.objects:
                # Calculate similarity score (distance to similarity)
                distance = obj.metadata.distance
                similarity = 1 - distance if distance is not None else 0
                
                # Apply threshold if specified
                if threshold is not None and similarity < threshold:
                    continue
                
                results.append({
                    "content": obj.properties.get("content", ""),
                    "source": obj.properties.get("source", ""),
                    "chunk_id": obj.properties.get("chunk_id", 0),
                    "similarity": round(similarity, 4),
                    "metadata": obj.properties.get("metadata", "{}"),
                })
            
            return results
            
        except Exception as e:
            print(f"✗ Error searching documents: {e}")
            return []
    
    def get_collection_count(self) -> int:
        """Get the number of documents in the collection."""
        if not self.collection:
            return 0
        
        try:
            response = self.collection.aggregate.over_all(total_count=True)
            return response.total_count
        except Exception as e:
            print(f"✗ Error getting collection count: {e}")
            return 0
    
    def delete_all(self):
        """Delete all documents from the collection."""
        if not self.collection:
            return
        
        try:
            self.client.collections.delete(COLLECTION_NAME)
            print(f"✓ Deleted collection '{COLLECTION_NAME}'")
            # Recreate the schema
            self._setup_schema()
        except Exception as e:
            print(f"✗ Error deleting collection: {e}")
    
    def close(self):
        """Close the Weaviate client connection."""
        if self.client:
            self.client.close()
            print("✓ Closed Weaviate connection")


# Singleton instance
_client = None


def get_weaviate_client() -> WeaviateClient:
    """Get or create the singleton Weaviate client."""
    global _client
    if _client is None:
        _client = WeaviateClient()
        _client.connect()
    return _client
