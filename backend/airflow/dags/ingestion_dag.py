"""
Airflow DAG for document ingestion pipeline.

This DAG handles:
1. Scanning for new PDF documents
2. Extracting text from PDFs
3. Splitting text into chunks
4. Generating embeddings
5. Storing in ChromaDB vector store
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

# Default arguments for the DAG
default_args = {
    "owner": "rag-portfolio",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def scan_for_new_documents(**context) -> List[str]:
    """
    Scan the raw data directory for new PDF files.
    
    Returns:
        List of paths to new PDF files
    """
    import os
    from pathlib import Path
    
    # TODO: Update these paths based on your environment
    raw_dir = Path("/app/data/raw")
    processed_marker_dir = Path("/app/data/processed/.markers")
    
    processed_marker_dir.mkdir(parents=True, exist_ok=True)
    
    # Get all PDF files
    pdf_files = list(raw_dir.glob("*.pdf"))
    
    # Filter out already processed files
    new_files = []
    for pdf_path in pdf_files:
        marker_file = processed_marker_dir / f"{pdf_path.stem}.processed"
        if not marker_file.exists():
            new_files.append(str(pdf_path))
    
    print(f"Found {len(new_files)} new PDF files to process")
    
    # Store in XCom for downstream tasks
    context["ti"].xcom_push(key="new_files", value=new_files)
    
    return new_files


def extract_text(**context) -> List[Dict[str, Any]]:
    """
    Extract text from PDF files.
    
    Returns:
        List of extracted document data
    """
    import sys
    sys.path.insert(0, "/app")
    
    from app.utils.pdf_processor import PDFProcessor
    
    ti = context["ti"]
    new_files = ti.xcom_pull(key="new_files", task_ids="scan_documents")
    
    if not new_files:
        print("No new files to process")
        return []
    
    processor = PDFProcessor()
    extracted_docs = []
    
    for file_path in new_files:
        try:
            pdf_doc = processor.process_file(file_path)
            
            doc_data = {
                "file_path": file_path,
                "filename": pdf_doc.filename,
                "title": pdf_doc.title,
                "author": pdf_doc.author,
                "num_pages": pdf_doc.num_pages,
                "full_text": pdf_doc.full_text,
                "pages": [
                    {
                        "page_number": page.page_number,
                        "text": page.text,
                    }
                    for page in pdf_doc.pages
                ],
                "metadata": pdf_doc.metadata,
            }
            extracted_docs.append(doc_data)
            
            print(f"Extracted text from {pdf_doc.filename}: {pdf_doc.num_pages} pages")
            
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            continue
    
    ti.xcom_push(key="extracted_docs", value=extracted_docs)
    return extracted_docs


def split_into_chunks(**context) -> List[Dict[str, Any]]:
    """
    Split extracted text into chunks.
    
    Returns:
        List of chunk data
    """
    import sys
    sys.path.insert(0, "/app")
    
    from app.utils.text_splitter import TextSplitter
    
    ti = context["ti"]
    extracted_docs = ti.xcom_pull(key="extracted_docs", task_ids="extract_text")
    
    if not extracted_docs:
        print("No documents to split")
        return []
    
    splitter = TextSplitter(chunk_size=1000, chunk_overlap=200)
    all_chunks = []
    
    for doc in extracted_docs:
        chunks = splitter.split_by_page(doc["pages"])
        
        for chunk in chunks:
            chunk_data = {
                "file_path": doc["file_path"],
                "filename": doc["filename"],
                "title": doc["title"],
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "page": chunk.metadata.get("page"),
                "metadata": {
                    **chunk.metadata,
                    "author": doc["author"],
                },
            }
            all_chunks.append(chunk_data)
        
        print(f"Split {doc['filename']} into {len(chunks)} chunks")
    
    ti.xcom_push(key="chunks", value=all_chunks)
    return all_chunks


def generate_embeddings(**context) -> List[Dict[str, Any]]:
    """
    Generate embeddings for all chunks.
    
    Returns:
        List of chunks with embeddings
    """
    import sys
    sys.path.insert(0, "/app")
    
    from app.services.embedding_service import EmbeddingService
    
    ti = context["ti"]
    chunks = ti.xcom_pull(key="chunks", task_ids="split_chunks")
    
    if not chunks:
        print("No chunks to embed")
        return []
    
    embedding_service = EmbeddingService()
    
    # Generate embeddings in batches
    batch_size = 32
    all_embeddings = []
    
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c["content"] for c in batch]
        
        embeddings = embedding_service.embed_texts(texts)
        
        for chunk, embedding in zip(batch, embeddings):
            chunk["embedding"] = embedding
            all_embeddings.append(chunk)
        
        print(f"Generated embeddings for batch {i // batch_size + 1}")
    
    ti.xcom_push(key="embedded_chunks", value=all_embeddings)
    return all_embeddings


def store_in_vector_db(**context) -> Dict[str, Any]:
    """
    Store chunks and embeddings in ChromaDB.
    
    Returns:
        Storage statistics
    """
    import sys
    sys.path.insert(0, "/app")
    
    from pathlib import Path
    from uuid import uuid4
    
    from app.db.vector_store import VectorStore
    
    ti = context["ti"]
    embedded_chunks = ti.xcom_pull(key="embedded_chunks", task_ids="generate_embeddings")
    
    if not embedded_chunks:
        print("No chunks to store")
        return {"documents_stored": 0, "chunks_stored": 0}
    
    vector_store = VectorStore()
    
    # Prepare data for storage
    documents = [c["content"] for c in embedded_chunks]
    embeddings = [c["embedding"] for c in embedded_chunks]
    ids = [str(uuid4()) for _ in embedded_chunks]
    metadatas = [
        {
            "filename": c["filename"],
            "title": c["title"],
            "chunk_index": c["chunk_index"],
            "page": c.get("page"),
        }
        for c in embedded_chunks
    ]
    
    # Store in vector database
    vector_store.add_documents(
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids,
    )
    
    # Mark files as processed
    processed_marker_dir = Path("/app/data/processed/.markers")
    processed_files = set()
    
    for chunk in embedded_chunks:
        file_path = Path(chunk["file_path"])
        if file_path.stem not in processed_files:
            marker_file = processed_marker_dir / f"{file_path.stem}.processed"
            marker_file.touch()
            processed_files.add(file_path.stem)
    
    stats = {
        "documents_stored": len(processed_files),
        "chunks_stored": len(embedded_chunks),
        "vector_store_count": vector_store.count(),
    }
    
    print(f"Stored {stats['chunks_stored']} chunks from {stats['documents_stored']} documents")
    
    return stats


# Create the DAG
with DAG(
    dag_id="document_ingestion",
    default_args=default_args,
    description="Ingest PDF documents into the RAG system",
    schedule_interval="0 2 * * *",  # Run daily at 2 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["rag", "ingestion", "pdf"],
) as dag:
    
    # Task 1: Scan for new documents
    scan_task = PythonOperator(
        task_id="scan_documents",
        python_callable=scan_for_new_documents,
        provide_context=True,
    )
    
    # Task 2: Extract text from PDFs
    extract_task = PythonOperator(
        task_id="extract_text",
        python_callable=extract_text,
        provide_context=True,
    )
    
    # Task 3: Split text into chunks
    split_task = PythonOperator(
        task_id="split_chunks",
        python_callable=split_into_chunks,
        provide_context=True,
    )
    
    # Task 4: Generate embeddings
    embed_task = PythonOperator(
        task_id="generate_embeddings",
        python_callable=generate_embeddings,
        provide_context=True,
    )
    
    # Task 5: Store in vector database
    store_task = PythonOperator(
        task_id="store_vectors",
        python_callable=store_in_vector_db,
        provide_context=True,
    )
    
    # Define task dependencies
    scan_task >> extract_task >> split_task >> embed_task >> store_task
