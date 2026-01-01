"""Document ingestion pipeline for RAG system."""

import os
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings

from weaviate_client import get_weaviate_client

load_dotenv()

# Configuration
DATA_DIR = os.getenv("DATA_DIR", "data/documents")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


class DocumentIngestionPipeline:
    """Handles loading, splitting, embedding, and storing documents."""
    
    def __init__(self):
        """Initialize the ingestion pipeline."""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Use local HuggingFace embeddings (free, no API key needed)
        print(f"Using local HuggingFace embeddings: {EMBEDDING_MODEL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        self.weaviate_client = get_weaviate_client()
    
    def load_documents(self, directory: str = DATA_DIR) -> List[Dict[str, Any]]:
        """
        Load all supported documents from a directory.
        
        Args:
            directory: Path to directory containing documents
            
        Returns:
            List of document dicts with content and metadata
        """
        documents = []
        data_path = Path(directory)
        
        if not data_path.exists():
            print(f"✗ Data directory not found: {directory}")
            return documents
        
        # Find all supported files
        supported_extensions = ['.txt', '.pdf']
        files = [
            f for f in data_path.rglob('*')
            if f.is_file() and f.suffix.lower() in supported_extensions
        ]
        
        if not files:
            print(f"✗ No supported files found in {directory}")
            return documents
        
        print(f"Found {len(files)} document(s) to process...")
        
        # Load each file
        for file_path in files:
            try:
                if file_path.suffix.lower() == '.txt':
                    loader = TextLoader(str(file_path), encoding='utf-8')
                elif file_path.suffix.lower() == '.pdf':
                    loader = PyPDFLoader(str(file_path))
                else:
                    continue
                
                loaded_docs = loader.load()
                
                # Add source metadata
                for doc in loaded_docs:
                    doc.metadata['source'] = file_path.name
                    doc.metadata['file_path'] = str(file_path)
                
                documents.extend(loaded_docs)
                print(f"  ✓ Loaded: {file_path.name}")
                
            except Exception as e:
                print(f"  ✗ Error loading {file_path.name}: {e}")
        
        return documents
    
    def split_documents(self, documents: List[Any]) -> List[Dict[str, Any]]:
        """
        Split documents into chunks.
        
        Args:
            documents: List of LangChain documents
            
        Returns:
            List of chunk dicts with content and metadata
        """
        print(f"\nSplitting {len(documents)} document(s) into chunks...")
        
        chunks = self.text_splitter.split_documents(documents)
        
        # Format chunks with metadata
        formatted_chunks = []
        for i, chunk in enumerate(chunks):
            formatted_chunks.append({
                'content': chunk.page_content,
                'metadata': {
                    'source': chunk.metadata.get('source', 'unknown'),
                    'chunk_id': i,
                    'file_path': chunk.metadata.get('file_path', ''),
                    'page': chunk.metadata.get('page', 0)
                }
            })
        
        print(f"  ✓ Created {len(formatted_chunks)} chunks")
        return formatted_chunks
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for text chunks.
        
        Args:
            texts: List of text strings
            
        Returns:
            List of embedding vectors
        """
        print(f"\nGenerating embeddings for {len(texts)} chunks...")
        
        try:
            embeddings = self.embeddings.embed_documents(texts)
            print(f"  ✓ Generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            print(f"  ✗ Error generating embeddings: {e}")
            raise
    
    def store_in_weaviate(
        self,
        chunks: List[Dict[str, Any]],
        embeddings: List[List[float]]
    ) -> List[str]:
        """
        Store chunks and embeddings in Weaviate.
        
        Args:
            chunks: List of chunk dicts
            embeddings: List of embedding vectors
            
        Returns:
            List of document UUIDs
        """
        print(f"\nStoring {len(chunks)} chunks in Weaviate...")
        
        texts = [chunk['content'] for chunk in chunks]
        metadatas = [chunk['metadata'] for chunk in chunks]
        
        try:
            uuids = self.weaviate_client.add_documents(texts, embeddings, metadatas)
            print(f"  ✓ Stored {len(uuids)} chunks")
            return uuids
        except Exception as e:
            print(f"  ✗ Error storing in Weaviate: {e}")
            raise
    
    def ingest(self, directory: str = DATA_DIR, clear_existing: bool = False) -> int:
        """
        Run the complete ingestion pipeline.
        
        Args:
            directory: Path to directory containing documents
            clear_existing: Whether to clear existing documents first
            
        Returns:
            Number of chunks ingested
        """
        print("\n" + "="*60)
        print("DOCUMENT INGESTION PIPELINE")
        print("="*60 + "\n")
        
        # Clear existing data if requested
        if clear_existing:
            print("Clearing existing documents...")
            self.weaviate_client.delete_all()
            print()
        
        # Load documents
        documents = self.load_documents(directory)
        if not documents:
            print("\n✗ No documents to ingest")
            return 0
        
        # Split into chunks
        chunks = self.split_documents(documents)
        if not chunks:
            print("\n✗ No chunks created")
            return 0
        
        # Generate embeddings
        texts = [chunk['content'] for chunk in chunks]
        embeddings = self.generate_embeddings(texts)
        
        # Store in Weaviate
        self.store_in_weaviate(chunks, embeddings)
        
        # Summary
        print("\n" + "="*60)
        print(f"✓ INGESTION COMPLETE")
        print(f"  Documents processed: {len(documents)}")
        print(f"  Chunks created: {len(chunks)}")
        print(f"  Total in database: {self.weaviate_client.get_collection_count()}")
        print("="*60 + "\n")
        
        return len(chunks)


def main():
    """Run the ingestion pipeline from command line."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest documents into Weaviate")
    parser.add_argument(
        '--data-dir',
        type=str,
        default=DATA_DIR,
        help='Directory containing documents to ingest'
    )
    parser.add_argument(
        '--clear',
        action='store_true',
        help='Clear existing documents before ingesting'
    )
    
    args = parser.parse_args()
    
    # Run ingestion
    pipeline = DocumentIngestionPipeline()
    pipeline.ingest(directory=args.data_dir, clear_existing=args.clear)


if __name__ == "__main__":
    main()
