"""
Document Ingestion DAG for RAG System

This DAG processes uploaded documents through the following pipeline:
1. Detect new files in upload directory
2. Extract text from PDFs
3. Split text into chunks
4. Generate embeddings
5. Store in ChromaDB vector database
6. Update metadata in PostgreSQL
"""

from datetime import datetime, timedelta
from pathlib import Path
import os
import json
import requests
from typing import List, Dict, Any

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

# Default arguments for the DAG
default_args = {
    'owner': 'rag-system',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

# DAG definition
dag = DAG(
    'document_ingestion_pipeline',
    default_args=default_args,
    description='Process uploaded documents and ingest into RAG system',
    schedule_interval=timedelta(minutes=5),  # Check for new files every 5 minutes
    start_date=days_ago(1),
    catchup=False,
    tags=['rag', 'ingestion', 'documents'],
)


def scan_upload_directory(**context):
    """
    Scan the upload directory for new PDF files.
    Returns list of file paths to process.
    """
    upload_dir = Path('/app/data/uploads')
    processed_dir = Path('/app/data/processed')
    
    # Create directories if they don't exist
    upload_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    # Find all PDF files in upload directory
    pdf_files = list(upload_dir.glob('*.pdf'))
    
    if not pdf_files:
        print("No new files to process")
        return []
    
    file_paths = [str(f) for f in pdf_files]
    print(f"Found {len(file_paths)} files to process: {file_paths}")
    
    # Push to XCom for next tasks
    context['task_instance'].xcom_push(key='files_to_process', value=file_paths)
    return file_paths


def process_document(file_path: str) -> Dict[str, Any]:
    """
    Process a single document by calling the backend API.
    """
    backend_url = os.getenv('BACKEND_API_URL', 'http://backend:8000')
    
    try:
        # Read the file
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/pdf')}
            
            # Call backend ingestion endpoint
            response = requests.post(
                f'{backend_url}/api/v1/pipeline/ingest',
                files=files,
                timeout=300  # 5 minutes timeout
            )
            
            response.raise_for_status()
            result = response.json()
            
            print(f"Successfully processed {file_path}")
            print(f"Result: {json.dumps(result, indent=2)}")
            
            return {
                'file_path': file_path,
                'status': 'success',
                'result': result
            }
            
    except Exception as e:
        print(f"Error processing {file_path}: {str(e)}")
        return {
            'file_path': file_path,
            'status': 'error',
            'error': str(e)
        }


def process_all_documents(**context):
    """
    Process all documents found in the upload directory.
    """
    task_instance = context['task_instance']
    files_to_process = task_instance.xcom_pull(
        task_ids='scan_uploads',
        key='files_to_process'
    )
    
    if not files_to_process:
        print("No files to process")
        return []
    
    results = []
    for file_path in files_to_process:
        result = process_document(file_path)
        results.append(result)
    
    # Push results to XCom
    task_instance.xcom_push(key='processing_results', value=results)
    
    # Log summary
    success_count = sum(1 for r in results if r['status'] == 'success')
    error_count = len(results) - success_count
    print(f"\nProcessing Summary:")
    print(f"  Total files: {len(results)}")
    print(f"  Successful: {success_count}")
    print(f"  Errors: {error_count}")
    
    return results


def move_processed_files(**context):
    """
    Move successfully processed files to the processed directory.
    """
    task_instance = context['task_instance']
    results = task_instance.xcom_pull(
        task_ids='process_documents',
        key='processing_results'
    )
    
    if not results:
        print("No results to process")
        return
    
    processed_dir = Path('/app/data/processed')
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    for result in results:
        if result['status'] == 'success':
            file_path = Path(result['file_path'])
            
            # Create timestamped filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            new_filename = f"{timestamp}_{file_path.name}"
            new_path = processed_dir / new_filename
            
            # Move file
            file_path.rename(new_path)
            print(f"Moved {file_path} to {new_path}")


def send_completion_notification(**context):
    """
    Send notification about processing completion.
    Could be extended to send emails, Slack messages, etc.
    """
    task_instance = context['task_instance']
    results = task_instance.xcom_pull(
        task_ids='process_documents',
        key='processing_results'
    )
    
    if not results:
        return
    
    success_count = sum(1 for r in results if r['status'] == 'success')
    error_count = len(results) - success_count
    
    notification = {
        'timestamp': datetime.now().isoformat(),
        'total_files': len(results),
        'successful': success_count,
        'errors': error_count,
        'details': results
    }
    
    # Save notification to file
    notification_file = Path('/app/data/notifications') / f"ingestion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    notification_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(notification_file, 'w') as f:
        json.dump(notification, f, indent=2)
    
    print(f"Notification saved to {notification_file}")
    print(f"Processing completed: {success_count} successful, {error_count} errors")


# Define tasks
scan_uploads_task = PythonOperator(
    task_id='scan_uploads',
    python_callable=scan_upload_directory,
    dag=dag,
)

process_documents_task = PythonOperator(
    task_id='process_documents',
    python_callable=process_all_documents,
    dag=dag,
)

move_files_task = PythonOperator(
    task_id='move_processed_files',
    python_callable=move_processed_files,
    dag=dag,
)

notify_task = PythonOperator(
    task_id='send_notification',
    python_callable=send_completion_notification,
    dag=dag,
)

# Define task dependencies
scan_uploads_task >> process_documents_task >> move_files_task >> notify_task
