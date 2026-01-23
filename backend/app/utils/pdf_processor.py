"""
PDF processing utilities.

Provides functions for extracting text and metadata from PDF documents
using PyMuPDF with support for Arabic and English text.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class PDFPage:
    """Represents a single page from a PDF document."""
    
    page_number: int
    text: str
    char_count: int
    word_count: int


@dataclass
class PDFDocument:
    """Represents a processed PDF document."""
    
    filename: str
    file_path: str
    title: Optional[str]
    author: Optional[str]
    subject: Optional[str]
    num_pages: int
    pages: List[PDFPage]
    metadata: Dict[str, Any]
    
    @property
    def full_text(self) -> str:
        """Get full document text."""
        return "\n\n".join(page.text for page in self.pages if page.text)
    
    @property
    def total_chars(self) -> int:
        """Get total character count."""
        return sum(page.char_count for page in self.pages)
    
    @property
    def total_words(self) -> int:
        """Get total word count."""
        return sum(page.word_count for page in self.pages)


class PDFProcessor:
    """
    Processor for extracting text and metadata from PDF files.
    
    Features:
    - Text extraction with layout preservation
    - Metadata extraction (title, author, dates)
    - Support for Arabic and English text
    - Page-by-page processing
    """

    def __init__(self) -> None:
        """Initialize the PDF processor."""
        logger.info("PDF processor initialized")

    def process_file(self, file_path: str) -> PDFDocument:
        """
        Process a single PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            PDFDocument: Processed document with text and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file is not a valid PDF
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Not a PDF file: {file_path}")
        
        logger.info(f"Processing PDF: {path.name}")
        
        try:
            doc = fitz.open(file_path)
            
            # Extract metadata
            metadata = self._extract_metadata(doc)
            
            # Extract text from each page
            pages = []
            for page_num in range(len(doc)):
                page_data = self._extract_page_text(doc[page_num], page_num + 1)
                pages.append(page_data)
            
            doc.close()
            
            pdf_doc = PDFDocument(
                filename=path.name,
                file_path=str(path.absolute()),
                title=metadata.get("title"),
                author=metadata.get("author"),
                subject=metadata.get("subject"),
                num_pages=len(pages),
                pages=pages,
                metadata=metadata,
            )
            
            logger.info(
                f"Processed {pdf_doc.filename}: {pdf_doc.num_pages} pages, "
                f"{pdf_doc.total_words} words"
            )
            
            return pdf_doc
            
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
            raise

    def _extract_metadata(self, doc: fitz.Document) -> Dict[str, Any]:
        """
        Extract metadata from a PDF document.
        
        Args:
            doc: PyMuPDF document object
            
        Returns:
            dict: Document metadata
        """
        metadata = doc.metadata or {}
        
        return {
            "title": metadata.get("title") or None,
            "author": metadata.get("author") or None,
            "subject": metadata.get("subject") or None,
            "keywords": metadata.get("keywords") or None,
            "creator": metadata.get("creator") or None,
            "producer": metadata.get("producer") or None,
            "creation_date": metadata.get("creationDate") or None,
            "modification_date": metadata.get("modDate") or None,
            "format": metadata.get("format") or None,
            "encryption": metadata.get("encryption") or None,
        }

    def _extract_page_text(self, page: fitz.Page, page_number: int) -> PDFPage:
        """
        Extract text from a single PDF page.
        
        Args:
            page: PyMuPDF page object
            page_number: 1-indexed page number
            
        Returns:
            PDFPage: Extracted page data
        """
        # Extract text with layout preservation
        text = page.get_text("text")
        
        # Clean the text
        text = self._clean_text(text)
        
        # Count characters and words
        char_count = len(text)
        word_count = len(text.split()) if text else 0
        
        return PDFPage(
            page_number=page_number,
            text=text,
            char_count=char_count,
            word_count=word_count,
        )

    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text.
        
        Args:
            text: Raw extracted text
            
        Returns:
            str: Cleaned text
        """
        if not text:
            return ""
        
        # Replace multiple whitespace with single space
        import re
        text = re.sub(r'\s+', ' ', text)
        
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text

    def process_directory(
        self,
        directory: str,
        recursive: bool = True,
    ) -> List[PDFDocument]:
        """
        Process all PDF files in a directory.
        
        Args:
            directory: Path to directory
            recursive: Whether to search subdirectories
            
        Returns:
            List[PDFDocument]: List of processed documents
        """
        dir_path = Path(directory)
        
        if not dir_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        if not dir_path.is_dir():
            raise ValueError(f"Not a directory: {directory}")
        
        # Find PDF files
        if recursive:
            pdf_files = list(dir_path.rglob("*.pdf"))
        else:
            pdf_files = list(dir_path.glob("*.pdf"))
        
        logger.info(f"Found {len(pdf_files)} PDF files in {directory}")
        
        documents = []
        for pdf_path in pdf_files:
            try:
                doc = self.process_file(str(pdf_path))
                documents.append(doc)
            except Exception as e:
                logger.error(f"Failed to process {pdf_path}: {e}")
                continue
        
        return documents

    def extract_text_by_pages(
        self,
        file_path: str,
        start_page: int = 1,
        end_page: Optional[int] = None,
    ) -> str:
        """
        Extract text from specific pages of a PDF.
        
        Args:
            file_path: Path to PDF file
            start_page: Starting page (1-indexed)
            end_page: Ending page (inclusive), or None for all pages
            
        Returns:
            str: Extracted text from specified pages
        """
        doc = fitz.open(file_path)
        
        start_idx = max(0, start_page - 1)
        end_idx = min(len(doc), end_page) if end_page else len(doc)
        
        texts = []
        for page_num in range(start_idx, end_idx):
            page = doc[page_num]
            text = self._clean_text(page.get_text("text"))
            if text:
                texts.append(text)
        
        doc.close()
        return "\n\n".join(texts)


def get_pdf_processor() -> PDFProcessor:
    """
    Get a PDF processor instance.
    
    Returns:
        PDFProcessor: PDF processor instance
    """
    return PDFProcessor()


def extract_text_from_pdf(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """
    Convenience function to extract text and metadata from a PDF.
    
    Args:
        file_path: Path to PDF file
        
    Returns:
        Tuple of (text, metadata)
    """
    processor = PDFProcessor()
    doc = processor.process_file(file_path)
    
    return doc.full_text, {
        "filename": doc.filename,
        "title": doc.title,
        "author": doc.author,
        "num_pages": doc.num_pages,
        "total_words": doc.total_words,
    }
