"""
ChromaDB vector store wrapper.

Provides a clean interface for interacting with ChromaDB
for document embeddings storage and retrieval.
"""

import os
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class VectorStore:
    """
    ChromaDB vector store wrapper for document embeddings.
    
    Provides methods for:
    - Adding documents with embeddings
    - Querying similar documents
    - Managing collections
    """

    def __init__(
        self,
        collection_name: Optional[str] = None,
        persist_directory: Optional[str] = None,
    ) -> None:
        """
        Initialize the vector store.
        
        Args:
            collection_name: Name of the ChromaDB collection
            persist_directory: Directory for persistent storage
        """
        self.collection_name = collection_name or settings.CHROMA_COLLECTION_NAME
        self.persist_directory = persist_directory or settings.CHROMA_PERSIST_DIRECTORY
        
        # Ensure persist directory exists
        os.makedirs(self.persist_directory, exist_ok=True)
        
        # Initialize ChromaDB client
        self._client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )
        
        # Get or create collection
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},  # Use cosine similarity
        )
        
        logger.info(
            f"Initialized VectorStore with collection '{self.collection_name}' "
            f"at '{self.persist_directory}'"
        )

    @property
    def collection(self):
        """Get the ChromaDB collection."""
        return self._collection

    def add_documents(
        self,
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> List[str]:
        """
        Add documents with embeddings to the vector store.
        
        Args:
            documents: List of document texts
            embeddings: List of embedding vectors
            metadatas: Optional list of metadata dictionaries
            ids: Optional list of document IDs
            
        Returns:
            List[str]: List of document IDs
        """
        if not documents:
            logger.warning("No documents to add")
            return []
        
        # Generate IDs if not provided
        if ids is None:
            ids = [str(uuid4()) for _ in documents]
        
        # Add default metadata if not provided
        if metadatas is None:
            metadatas = [{} for _ in documents]
        
        try:
            self._collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids,
            )
            logger.info(f"Added {len(documents)} documents to vector store")
            return ids
        except Exception as e:
            logger.error(f"Error adding documents to vector store: {e}")
            raise

    def query(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Query the vector store for similar documents.
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            where: Optional filter conditions
            include: What to include in results (documents, metadatas, distances)
            
        Returns:
            Dict[str, Any]: Query results with documents, distances, and metadata
        """
        if include is None:
            include = ["documents", "metadatas", "distances"]
        
        try:
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                include=include,
            )
            return results
        except Exception as e:
            logger.error(f"Error querying vector store: {e}")
            raise

    def query_with_scores(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """
        Query and return documents with similarity scores.
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            score_threshold: Minimum similarity score (0-1, higher is more similar)
            
        Returns:
            List of tuples: (document_text, similarity_score, metadata)
        """
        results = self.query(
            query_embedding=query_embedding,
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
        
        documents = results.get("documents", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        
        # Convert distances to similarity scores (1 - distance for cosine)
        scored_results = []
        for doc, dist, meta in zip(documents, distances, metadatas):
            similarity = 1 - dist  # Convert distance to similarity
            if score_threshold is None or similarity >= score_threshold:
                scored_results.append((doc, similarity, meta))
        
        return scored_results

    def delete(
        self,
        ids: Optional[List[str]] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Delete documents from the vector store.
        
        Args:
            ids: List of document IDs to delete
            where: Filter conditions for deletion
        """
        try:
            if ids:
                self._collection.delete(ids=ids)
                logger.info(f"Deleted {len(ids)} documents from vector store")
            elif where:
                self._collection.delete(where=where)
                logger.info(f"Deleted documents matching filter from vector store")
        except Exception as e:
            logger.error(f"Error deleting documents from vector store: {e}")
            raise

    def count(self) -> int:
        """
        Get the number of documents in the collection.
        
        Returns:
            int: Number of documents
        """
        return self._collection.count()

    def reset(self) -> None:
        """Reset the collection by deleting all documents."""
        try:
            self._client.delete_collection(self.collection_name)
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"Reset collection '{self.collection_name}'")
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise

    def get_collection_info(self) -> Dict[str, Any]:
        """
        Get information about the collection.
        
        Returns:
            Dict[str, Any]: Collection metadata and statistics
        """
        return {
            "name": self.collection_name,
            "count": self.count(),
            "persist_directory": self.persist_directory,
            "metadata": self._collection.metadata,
        }


# Global vector store instance
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """
    Get the global vector store instance.
    
    Returns:
        VectorStore: Singleton vector store instance
    """
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
