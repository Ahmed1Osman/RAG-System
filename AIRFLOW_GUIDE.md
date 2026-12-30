# 🌊 Apache Airflow Integration Guide

## 📋 Table of Contents
1. [What is Apache Airflow?](#what-is-apache-airflow)
2. [How Airflow Works in Our System](#how-airflow-works-in-our-system)
3. [File Upload Pipeline](#file-upload-pipeline)
4. [Architecture Overview](#architecture-overview)
5. [How to Use](#how-to-use)
6. [Understanding the DAG](#understanding-the-dag)
7. [Monitoring & Troubleshooting](#monitoring--troubleshooting)
8. [Advanced Concepts](#advanced-concepts)

---

## 🎯 What is Apache Airflow?

**Apache Airflow** is a platform to **programmatically author, schedule, and monitor workflows**.

### Key Concepts:

#### **DAG (Directed Acyclic Graph)**
- A **workflow** defined in Python code
- Collection of tasks with dependencies
- **Directed**: Tasks flow in one direction
- **Acyclic**: No circular dependencies

```python
# Simple DAG example
Task A → Task B → Task C
         ↓
       Task D
```

#### **Operators**
- Define what each task does
- **PythonOperator**: Run Python functions
- **BashOperator**: Run shell commands
- **HttpOperator**: Make API calls

#### **Scheduler**
- Runs in background
- Triggers DAGs based on schedule
- Manages task execution

#### **Webserver**
- Web UI for monitoring
- View DAG status, logs, metrics
- Manually trigger DAGs

---

## 🏗️ How Airflow Works in Our System

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     USER UPLOADS PDF                         │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React)                                            │
│  - FileUpload Component                                      │
│  - Drag & Drop Interface                                     │
└────────────────────┬────────────────────────────────────────┘
                     │ POST /api/v1/upload/file
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  Backend API (FastAPI)                                       │
│  - Upload Endpoint                                           │
│  - Saves to /app/data/uploads/                              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  File System                                                 │
│  /app/data/uploads/20260123_120000_abc123_resume.pdf       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  Airflow Scheduler (Checks every 5 minutes)                 │
│  - Scans /app/data/uploads/                                 │
│  - Triggers DAG if files found                              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  Document Ingestion DAG                                      │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐ │
│  │ Scan Uploads │ -> │   Process    │ -> │ Move Files   │ │
│  │              │    │  Documents   │    │              │ │
│  └──────────────┘    └──────────────┘    └──────────────┘ │
│                             │                               │
│                             ▼                               │
│                      ┌──────────────┐                       │
│                      │    Notify    │                       │
│                      └──────────────┘                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  Backend API /api/v1/pipeline/ingest                        │
│  1. Extract text from PDF                                   │
│  2. Split into chunks                                       │
│  3. Generate embeddings                                     │
│  4. Store in ChromaDB                                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  ChromaDB Vector Database                                   │
│  - Stores document embeddings                               │
│  - Ready for RAG queries                                    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📤 File Upload Pipeline

### Step-by-Step Process

#### **1. User Uploads File**
```typescript
// Frontend: components/upload/FileUpload.tsx
const formData = new FormData();
formData.append("file", file);

const response = await fetch("/api/v1/upload/file", {
  method: "POST",
  body: formData,
});
```

#### **2. Backend Saves File**
```python
# Backend: app/api/v1/upload.py
@router.post("/file")
async def upload_file(file: UploadFile):
    # Generate unique filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_filename = f"{timestamp}_{uuid}_{file.filename}"
    
    # Save to uploads directory
    file_path = UPLOAD_DIR / safe_filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
        "status": "pending",
        "message": "Airflow will process within 5 minutes"
    }
```

#### **3. Airflow Detects File**
```python
# DAG runs every 5 minutes
schedule_interval=timedelta(minutes=5)

def scan_upload_directory():
    upload_dir = Path('/app/data/uploads')
    pdf_files = list(upload_dir.glob('*.pdf'))
    return [str(f) for f in pdf_files]
```

#### **4. DAG Processes File**
```python
def process_document(file_path: str):
    # Call backend API
    with open(file_path, 'rb') as f:
        files = {'file': (filename, f, 'application/pdf')}
        response = requests.post(
            'http://backend:8000/api/v1/pipeline/ingest',
            files=files
        )
    return response.json()
```

#### **5. Backend Ingests Document**
```python
# Backend processes:
# 1. Extract text from PDF
# 2. Split into chunks (500 chars each)
# 3. Generate embeddings (384-dim vectors)
# 4. Store in ChromaDB
```

#### **6. File Moved to Processed**
```python
def move_processed_files():
    # Move successful files to /app/data/processed/
    file_path.rename(processed_dir / new_filename)
```

---

## 🎨 Architecture Overview

### Docker Services

```yaml
services:
  # Core Services
  postgres:       # Database for Airflow & RAG system
  redis:          # Reserved for caching (not used yet)
  chromadb:       # Vector database
  backend:        # FastAPI application
  frontend:       # Next.js application
  
  # Airflow Services
  airflow-init:       # Initialize Airflow DB & create admin user
  airflow-webserver:  # Web UI (port 8080)
  airflow-scheduler:  # Task scheduler
```

### Shared Volumes

```yaml
volumes:
  - ./airflow/dags:/opt/airflow/dags      # DAG definitions
  - ./airflow/logs:/opt/airflow/logs      # Execution logs
  - ./data:/app/data                       # Shared data directory
```

**Why Shared Volumes?**
- Airflow can access uploaded files
- Backend can process files
- All services see same data

---

## 🚀 How to Use

### Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | - |
| Backend API | http://localhost:8000 | - |
| Airflow UI | http://localhost:8080 | admin / admin |
| API Docs | http://localhost:8000/docs | - |

### Upload Files via Frontend

1. **Navigate to Upload Page**
   ```
   http://localhost:3000/upload
   ```

2. **Upload PDF Files**
   - Drag & drop PDF files
   - Or click "Select Files"
   - Maximum 10 files at once
   - Up to 50MB per file

3. **Monitor Status**
   - Files show "Uploaded" status
   - Check Airflow UI for processing status
   - Files processed within 5 minutes

### Upload Files via API

```bash
# Upload single file
curl -X POST http://localhost:8000/api/v1/upload/file \
  -F "file=@resume.pdf"

# Response
{
  "upload_id": "a1b2c3d4-...",
  "filename": "resume.pdf",
  "status": "pending",
  "message": "Airflow will process it within 5 minutes."
}
```

### Check Upload Status

```bash
curl http://localhost:8000/api/v1/upload/status

# Response
{
  "pending_count": 2,
  "processed_count": 15,
  "pending_files": ["file1.pdf", "file2.pdf"],
  "message": "2 files waiting for processing"
}
```

---

## 📊 Understanding the DAG

### DAG Configuration

```python
# airflow/dags/document_ingestion_dag.py

dag = DAG(
    'document_ingestion_pipeline',
    schedule_interval=timedelta(minutes=5),  # Run every 5 minutes
    start_date=days_ago(1),                  # Start from yesterday
    catchup=False,                           # Don't backfill
    tags=['rag', 'ingestion', 'documents'],
)
```

### Task Dependencies

```python
# Define execution order
scan_uploads_task >> process_documents_task >> move_files_task >> notify_task

# Reads as:
# 1. First scan for uploads
# 2. Then process documents
# 3. Then move processed files
# 4. Finally send notification
```

### Task Details

#### **Task 1: Scan Uploads**
```python
@task
def scan_upload_directory():
    """Find all PDF files in upload directory"""
    upload_dir = Path('/app/data/uploads')
    pdf_files = list(upload_dir.glob('*.pdf'))
    
    # Push to XCom for next task
    return [str(f) for f in pdf_files]
```

**XCom** = Cross-Communication between tasks

#### **Task 2: Process Documents**
```python
@task
def process_all_documents(files_to_process):
    """Process each file through backend API"""
    results = []
    for file_path in files_to_process:
        result = process_document(file_path)
        results.append(result)
    return results
```

#### **Task 3: Move Files**
```python
@task
def move_processed_files(results):
    """Move successful files to processed directory"""
    for result in results:
        if result['status'] == 'success':
            # Move file with timestamp
            file_path.rename(processed_dir / new_filename)
```

#### **Task 4: Notify**
```python
@task
def send_completion_notification(results):
    """Save processing summary"""
    notification = {
        'total_files': len(results),
        'successful': success_count,
        'errors': error_count
    }
    # Save to /app/data/notifications/
```

---

## 🔍 Monitoring & Troubleshooting

### Airflow Web UI

1. **Access Airflow**
   ```
   http://localhost:8080
   Login: admin / admin
   ```

2. **View DAGs**
   - See all DAGs
   - Toggle DAG on/off
   - Trigger manual run

3. **Monitor Runs**
   - Click on DAG name
   - View execution history
   - See task status (success/failed/running)

4. **View Logs**
   - Click on task instance
   - View detailed logs
   - Debug errors

### Common Issues

#### **Files Not Processing**

**Check 1: Is DAG enabled?**
```
Airflow UI → DAGs → Toggle switch should be ON
```

**Check 2: Check scheduler logs**
```bash
docker logs rag-airflow-scheduler
```

**Check 3: Manually trigger DAG**
```
Airflow UI → DAG → Play button (▶️)
```

#### **Processing Errors**

**View task logs:**
```
Airflow UI → DAG → Click task → View Log
```

**Check backend logs:**
```bash
docker logs rag-backend
```

#### **File Permissions**

```bash
# Ensure correct permissions
chmod 755 data/uploads
chmod 755 data/processed
```

---

## 🎓 Advanced Concepts

### Why Use Airflow?

#### **Without Airflow:**
```python
# Manual polling - inefficient
while True:
    files = check_for_files()
    if files:
        process_files(files)
    time.sleep(300)  # Check every 5 minutes
```

**Problems:**
- ❌ No retry logic
- ❌ No monitoring
- ❌ No task dependencies
- ❌ Hard to scale

#### **With Airflow:**
```python
# Declarative workflow
dag = DAG(schedule_interval='*/5 * * * *')

scan >> process >> move >> notify
```

**Benefits:**
- ✅ Automatic scheduling
- ✅ Built-in retries
- ✅ Web UI for monitoring
- ✅ Task dependency management
- ✅ Scalable (can add workers)

### Extending the Pipeline

#### **Add Email Notifications**

```python
from airflow.operators.email import EmailOperator

notify_email = EmailOperator(
    task_id='send_email',
    to='admin@example.com',
    subject='Document Processing Complete',
    html_content='Processed {{ ti.xcom_pull(task_ids="process_documents") | length }} files',
    dag=dag
)

move_files >> notify_email
```

#### **Add Data Quality Checks**

```python
@task
def validate_embeddings(results):
    """Verify embeddings were created"""
    for result in results:
        # Check if embeddings exist in ChromaDB
        if not check_embeddings(result['doc_id']):
            raise ValueError(f"Missing embeddings for {result['filename']}")
    return results

process >> validate_embeddings >> move_files
```

#### **Add Scheduled Cleanup**

```python
cleanup_dag = DAG(
    'cleanup_old_files',
    schedule_interval='@daily',  # Run daily at midnight
    start_date=days_ago(1),
)

@task
def cleanup_old_processed_files():
    """Delete files older than 30 days"""
    cutoff = datetime.now() - timedelta(days=30)
    for file in processed_dir.glob('*.pdf'):
        if file.stat().st_mtime < cutoff.timestamp():
            file.unlink()
```

### Airflow Executors

#### **LocalExecutor** (Current Setup)
- Runs tasks on same machine
- Good for development
- Limited parallelism

#### **CeleryExecutor** (Production)
```yaml
# Add Celery workers for scaling
services:
  airflow-worker-1:
    image: apache/airflow:2.8.0
    command: celery worker
  
  airflow-worker-2:
    image: apache/airflow:2.8.0
    command: celery worker
```

**Benefits:**
- Distribute tasks across multiple machines
- Process many files in parallel
- Better for production

### Monitoring Best Practices

#### **1. Set Up Alerts**
```python
default_args = {
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['admin@example.com'],
}
```

#### **2. Add SLAs (Service Level Agreements)**
```python
task = PythonOperator(
    task_id='process_documents',
    python_callable=process_all_documents,
    sla=timedelta(minutes=30),  # Alert if takes > 30 min
)
```

#### **3. Track Metrics**
```python
from airflow.models import Variable

# Increment counter
processed_count = Variable.get('total_processed', default_var=0)
Variable.set('total_processed', int(processed_count) + len(results))
```

---

## 🎯 Summary

### What You've Learned

1. **Apache Airflow** = Workflow orchestration platform
2. **DAG** = Workflow definition with task dependencies
3. **Scheduler** = Runs DAGs on schedule
4. **Operators** = Define what tasks do
5. **XCom** = Share data between tasks

### Your System Now Has

✅ **Automated file processing** - Upload and forget
✅ **Scheduled workflows** - Runs every 5 minutes
✅ **Monitoring UI** - Track everything in Airflow
✅ **Error handling** - Automatic retries
✅ **Scalability** - Easy to add more workers

### Next Steps

1. **Upload some PDFs** via http://localhost:3000/upload
2. **Watch Airflow process them** at http://localhost:8080
3. **Query your documents** in the chat interface
4. **Extend the DAG** with custom tasks

---

## 📚 Additional Resources

- [Apache Airflow Documentation](https://airflow.apache.org/docs/)
- [DAG Best Practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- [Airflow Concepts](https://airflow.apache.org/docs/apache-airflow/stable/concepts/index.html)

---

**Happy Orchestrating! 🚀**
