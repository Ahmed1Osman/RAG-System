"""
RAG (Retrieval-Augmented Generation) service.

Main service for handling RAG queries combining document retrieval
with language model generation.
"""

import time
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.logging import get_logger
from app.db.vector_store import VectorStore, get_vector_store
from app.schemas.chat import ChatResponse, SourceDocument
from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.llm_service import LLMService, get_llm_service

logger = get_logger(__name__)


# System prompt for the RAG assistant
RAG_SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions about a person's professional background, skills, and experience based on their documents (resume, certificates, portfolio).

Instructions:
1. Answer questions based ONLY on the provided context from the documents.
2. If the context doesn't contain enough information to answer, say so clearly.
3. Be concise but thorough in your responses.
4. When mentioning specific skills, experiences, or achievements, be specific and accurate.
5. If asked about something not in the documents, politely explain that you can only answer based on the available information.
6. Support both English and Arabic languages in your responses based on the user's query language.

Context from documents:
{context}

Remember: Only use information from the provided context. Do not make up or assume any information."""


class RAGService:
    """
    Main RAG service for retrieval-augmented generation.
    
    Combines:
    - Document retrieval from vector store
    - Context-aware response generation
    - Source document tracking
    - Performance metrics collection
    """

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        llm_service: Optional[LLMService] = None,
        vector_store: Optional[VectorStore] = None,
    ) -> None:
        """
        Initialize the RAG service.
        
        Args:
            embedding_service: Service for generating embeddings
            llm_service: Service for LLM interactions
            vector_store: ChromaDB vector store
        """
        self.embedding_service = embedding_service or get_embedding_service()
        self.llm_service = llm_service or get_llm_service()
        self.vector_store = vector_store or get_vector_store()
        
        logger.info("RAG service initialized")

    async def query(
        self,
        question: str,
        session_id: Optional[UUID] = None,
        top_k: int = 5,
        score_threshold: float = 0.5,
        temperature: float = 0.7,
        include_sources: bool = True,
        history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
    ) -> ChatResponse:
        """
        Process a RAG query and generate a response.
        
        Args:
            question: User's question
            session_id: Chat session ID for context
            top_k: Number of documents to retrieve
            score_threshold: Minimum similarity score
            temperature: LLM temperature
            include_sources: Whether to include source documents
            history: Conversation history
            
        Returns:
            ChatResponse: Generated response with sources and metrics
        """
        start_time = time.time()
        session_id = session_id or uuid4()
        message_id = uuid4()
        
        logger.info(f"Processing query: {question[:100]}...")
        
        try:
            # Step 1: Generate query embedding
            query_embedding = self.embedding_service.embed_text(question)
            
            # Step 2: Retrieve relevant documents
            retrieved_docs = self.vector_store.query_with_scores(
                query_embedding=query_embedding,
                n_results=top_k,
                score_threshold=score_threshold,
            )
            
            # Step 3: Build context from retrieved documents
            context, sources = self._build_context(retrieved_docs, include_sources)
            
            if not context:
                logger.warning("No relevant documents found for query")
                context = "No relevant documents found. Please provide more context or rephrase your question."
            
            # Step 4: Generate response
            system_prompt = RAG_SYSTEM_PROMPT.format(context=context)
            
            # Use model override if provided
            llm_to_use = self.llm_service
            model_name = self.llm_service.model_name
            
            if model:
                from app.services.llm_service import LLMService
                llm_to_use = LLMService(
                    use_local=False,
                    model_name=model,
                    temperature=temperature,
                )
                model_name = model
            
            response_text = await llm_to_use.generate(
                prompt=question,
                system_prompt=system_prompt,
                history=history,
                temperature=temperature,
            )
            
            # Calculate metrics
            end_time = time.time()
            latency_ms = int((end_time - start_time) * 1000)
            
            metrics = {
                "latency_ms": latency_ms,
                "documents_retrieved": len(retrieved_docs),
                "context_length": len(context),
                "model": model_name,
            }
            
            logger.info(f"Query processed in {latency_ms}ms, retrieved {len(retrieved_docs)} docs")
            
            return ChatResponse(
                message=response_text,
                session_id=session_id,
                message_id=message_id,
                sources=sources if include_sources else [],
                metrics=metrics,
            )
            
        except Exception as e:
            logger.error(f"Error processing RAG query: {e}")
            raise

    async def query_stream(
        self,
        question: str,
        session_id: Optional[UUID] = None,
        top_k: int = 5,
        score_threshold: float = 0.5,
        temperature: float = 0.7,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncGenerator[Tuple[str, Optional[List[SourceDocument]]], None]:
        """
        Process a RAG query with streaming response.
        
        Args:
            question: User's question
            session_id: Chat session ID
            top_k: Number of documents to retrieve
            score_threshold: Minimum similarity score
            temperature: LLM temperature
            history: Conversation history
            
        Yields:
            Tuple of (token, sources) - sources only on first yield
        """
        logger.info(f"Processing streaming query: {question[:100]}...")
        
        try:
            # Generate query embedding
            query_embedding = self.embedding_service.embed_text(question)
            
            # Retrieve relevant documents
            retrieved_docs = self.vector_store.query_with_scores(
                query_embedding=query_embedding,
                n_results=top_k,
                score_threshold=score_threshold,
            )
            
            # Build context
            context, sources = self._build_context(retrieved_docs, include_sources=True)
            
            if not context:
                context = "No relevant documents found."
            
            # Generate streaming response
            system_prompt = RAG_SYSTEM_PROMPT.format(context=context)
            
            first_token = True
            async for token in self.llm_service.generate_stream(
                prompt=question,
                system_prompt=system_prompt,
                history=history,
                temperature=temperature,
            ):
                if first_token:
                    yield (token, sources)
                    first_token = False
                else:
                    yield (token, None)
                    
        except Exception as e:
            logger.error(f"Error in streaming query: {e}")
            raise

    def _build_context(
        self,
        retrieved_docs: List[Tuple[str, float, Dict[str, Any]]],
        include_sources: bool = True,
    ) -> Tuple[str, List[SourceDocument]]:
        """
        Build context string and source documents from retrieved documents.
        
        Args:
            retrieved_docs: List of (content, score, metadata) tuples
            include_sources: Whether to build source documents
            
        Returns:
            Tuple of (context_string, source_documents)
        """
        if not retrieved_docs:
            return "", []
        
        context_parts = []
        sources = []
        
        for i, (content, score, metadata) in enumerate(retrieved_docs, 1):
            # Build context part
            context_parts.append(f"[Document {i}]:\n{content}")
            
            # Build source document
            if include_sources:
                source = SourceDocument(
                    content=content[:500] + "..." if len(content) > 500 else content,
                    document_id=metadata.get("document_id"),
                    document_title=metadata.get("title") or metadata.get("filename"),
                    page_number=metadata.get("page"),
                    similarity_score=round(score, 4),
                    metadata=metadata,
                )
                sources.append(source)
        
        context = "\n\n".join(context_parts)
        return context, sources

    async def add_documents(
        self,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> List[str]:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of document texts
            metadatas: Optional metadata for each document
            ids: Optional IDs for each document
            
        Returns:
            List[str]: Document IDs
        """
        logger.info(f"Adding {len(documents)} documents to vector store")
        
        # Generate embeddings
        embeddings = self.embedding_service.embed_texts(documents)
        
        # Add to vector store
        doc_ids = self.vector_store.add_documents(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )
        
        return doc_ids

    async def delete_documents(
        self,
        ids: Optional[List[str]] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Delete documents from the vector store.
        
        Args:
            ids: Document IDs to delete
            where: Filter conditions
        """
        self.vector_store.delete(ids=ids, where=where)
        logger.info(f"Deleted documents from vector store")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the RAG service.
        
        Returns:
            dict: Service statistics
        """
        return {
            "vector_store": self.vector_store.get_collection_info(),
            "embedding_model": self.embedding_service.get_model_info(),
            "llm": {
                "model": self.llm_service.model_name,
                "use_local": self.llm_service.use_local,
            },
        }

    async def close(self) -> None:
        """Clean up resources."""
        logger.info("Closing RAG service")
        # Add any cleanup logic here


# Singleton instance
_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """
    Get the global RAG service instance.
    
    Returns:
        RAGService: Singleton RAG service
    """
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
