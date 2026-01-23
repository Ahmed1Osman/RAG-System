"""
Text splitting utilities for document chunking.

Provides intelligent text chunking for RAG applications with
configurable chunk size, overlap, and metadata preservation.
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TextChunk:
    """Represents a chunk of text with metadata."""
    
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    metadata: Dict[str, Any]
    
    @property
    def char_count(self) -> int:
        """Get character count of the chunk."""
        return len(self.content)
    
    @property
    def word_count(self) -> int:
        """Get word count of the chunk."""
        return len(self.content.split())


class TextSplitter:
    """
    Text splitter for creating document chunks.
    
    Uses LangChain's RecursiveCharacterTextSplitter with
    customizable separators for intelligent splitting.
    """

    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
        length_function: Optional[Callable[[str], int]] = None,
        separators: Optional[List[str]] = None,
    ) -> None:
        """
        Initialize the text splitter.
        
        Args:
            chunk_size: Maximum size of each chunk
            chunk_overlap: Overlap between consecutive chunks
            length_function: Function to measure text length
            separators: List of separators to use for splitting
        """
        self.chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.RAG_CHUNK_OVERLAP
        self.length_function = length_function or len
        
        # Default separators optimized for documents
        self.separators = separators or [
            "\n\n\n",  # Multiple newlines (section breaks)
            "\n\n",    # Paragraph breaks
            "\n",      # Line breaks
            ". ",      # Sentence ends
            "؟ ",      # Arabic question mark
            "! ",      # Exclamation
            "? ",      # Question mark
            "; ",      # Semicolon
            ", ",      # Comma
            " ",       # Space
            "",        # Character level
        ]
        
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=self.length_function,
            separators=self.separators,
            keep_separator=True,
        )
        
        logger.info(
            f"TextSplitter initialized: chunk_size={self.chunk_size}, "
            f"overlap={self.chunk_overlap}"
        )

    def split_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> List[TextChunk]:
        """
        Split text into chunks with metadata.
        
        Args:
            text: Text to split
            metadata: Base metadata to include in all chunks
            
        Returns:
            List[TextChunk]: List of text chunks
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for splitting")
            return []
        
        # Split text
        chunks_text = self._splitter.split_text(text)
        
        # Create chunk objects with metadata
        chunks = []
        current_pos = 0
        
        for i, chunk_text in enumerate(chunks_text):
            # Find position in original text
            start_pos = text.find(chunk_text, current_pos)
            if start_pos == -1:
                start_pos = current_pos
            end_pos = start_pos + len(chunk_text)
            
            # Build chunk metadata
            chunk_metadata = {
                **(metadata or {}),
                "chunk_index": i,
                "total_chunks": len(chunks_text),
                "start_char": start_pos,
                "end_char": end_pos,
            }
            
            chunk = TextChunk(
                content=chunk_text.strip(),
                chunk_index=i,
                start_char=start_pos,
                end_char=end_pos,
                metadata=chunk_metadata,
            )
            chunks.append(chunk)
            
            # Update position for next search
            current_pos = start_pos + 1
        
        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks

    def split_documents(
        self,
        documents: List[Dict[str, Any]],
        text_key: str = "content",
        metadata_key: str = "metadata",
    ) -> List[TextChunk]:
        """
        Split multiple documents into chunks.
        
        Args:
            documents: List of document dictionaries
            text_key: Key for document text
            metadata_key: Key for document metadata
            
        Returns:
            List[TextChunk]: All chunks from all documents
        """
        all_chunks = []
        
        for doc_idx, doc in enumerate(documents):
            text = doc.get(text_key, "")
            metadata = doc.get(metadata_key, {})
            
            # Add document index to metadata
            metadata["document_index"] = doc_idx
            
            chunks = self.split_text(text, metadata)
            all_chunks.extend(chunks)
        
        logger.info(
            f"Split {len(documents)} documents into {len(all_chunks)} total chunks"
        )
        return all_chunks

    def split_by_page(
        self,
        pages: List[Dict[str, Any]],
        text_key: str = "text",
        page_key: str = "page_number",
    ) -> List[TextChunk]:
        """
        Split text from multiple pages, preserving page information.
        
        Args:
            pages: List of page dictionaries
            text_key: Key for page text
            page_key: Key for page number
            
        Returns:
            List[TextChunk]: Chunks with page information
        """
        all_chunks = []
        global_chunk_index = 0
        
        for page in pages:
            text = page.get(text_key, "")
            page_num = page.get(page_key, 0)
            
            if not text.strip():
                continue
            
            # Split this page
            page_chunks = self._splitter.split_text(text)
            
            for local_idx, chunk_text in enumerate(page_chunks):
                chunk = TextChunk(
                    content=chunk_text.strip(),
                    chunk_index=global_chunk_index,
                    start_char=0,  # Within page
                    end_char=len(chunk_text),
                    metadata={
                        "page": page_num,
                        "page_chunk_index": local_idx,
                        "total_page_chunks": len(page_chunks),
                    },
                )
                all_chunks.append(chunk)
                global_chunk_index += 1
        
        return all_chunks


class SemanticTextSplitter(TextSplitter):
    """
    Advanced text splitter that tries to preserve semantic meaning.
    
    Uses natural language boundaries like sentences and paragraphs.
    """

    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> None:
        """Initialize semantic text splitter."""
        # Use sentence-aware separators
        separators = [
            "\n\n\n",
            "\n\n",
            "\n",
            ".\n",
            ". ",
            "؟\n",  # Arabic question mark
            "؟ ",
            "!\n",
            "! ",
            "?\n",
            "? ",
            ";\n",
            "; ",
            ":\n",
            ": ",
            ",\n",
            ", ",
            " ",
            "",
        ]
        
        super().__init__(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators,
        )


def get_text_splitter(
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    semantic: bool = False,
) -> TextSplitter:
    """
    Get a text splitter instance.
    
    Args:
        chunk_size: Maximum chunk size
        chunk_overlap: Overlap between chunks
        semantic: Whether to use semantic splitting
        
    Returns:
        TextSplitter: Text splitter instance
    """
    if semantic:
        return SemanticTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
    return TextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def split_text_simple(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> List[str]:
    """
    Simple function to split text into chunks.
    
    Args:
        text: Text to split
        chunk_size: Maximum chunk size
        chunk_overlap: Overlap between chunks
        
    Returns:
        List[str]: List of text chunks
    """
    splitter = TextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_text(text)
    return [chunk.content for chunk in chunks]
