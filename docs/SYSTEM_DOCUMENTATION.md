# 📘 Complete System Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture Deep Dive](#architecture-deep-dive)
3. [Technology Stack Explained](#technology-stack-explained)
4. [Implementation Details](#implementation-details)
5. [Data Flow](#data-flow)
6. [Key Components](#key-components)
7. [Design Decisions](#design-decisions)
8. [Performance Optimizations](#performance-optimizations)
9. [Security Considerations](#security-considerations)
10. [Troubleshooting Guide](#troubleshooting-guide)

---

## System Overview

### What is This System?

This is an **Intelligent Document Question-Answering System** built using **Retrieval-Augmented Generation (RAG)** technology. It allows users to upload documents (PDFs) and ask questions about them in natural language, receiving accurate, context-aware answers powered by Large Language Models (LLMs).

### Core Capabilities

1. **Document Ingestion**: Automatically processes uploaded PDFs
2. **Intelligent Search**: Finds relevant information using vector similarity
3. **Natural Conversations**: Chat interface with context awareness
4. **Multi-Model Support**: Switch between different AI models
5. **Quality Metrics**: Measures answer accuracy and relevance
6. **Automated Workflows**: Background processing with Apache Airflow

### Use Cases

- Personal knowledge base from your documents
- Resume/CV question answering for recruiters
- Document analysis and information extraction
- Research paper Q&A
- Technical documentation assistant

---

## Architecture Deep Dive

### Microservices Architecture

The system is built using a **microservices architecture** with the following services:

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENT LAYER                              │
│  - Web Browser                                               │
│  - Mobile Browser                                            │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  PRESENTATION LAYER                          │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Next.js Frontend (React + TypeScript)              │   │
│  │  - Server-Side Rendering (SSR)                      │   │
│  │  - Static Site Generation (SSG)                     │   │
│  │  - Client-Side Rendering (CSR)                      │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST API
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   APPLICATION LAYER                          │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  FastAPI Backend (Python)                           │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │   │
│  │  │  API       │  │  Business  │  │  Service   │    │   │
│  │  │  Endpoints │→ │  Logic     │→ │  Layer     │    │   │
│  │  └────────────┘  └────────────┘  └────────────┘    │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   DATA       │ │   CACHE      │ │   VECTOR     │
│   LAYER      │ │   LAYER      │ │   STORE      │
│              │ │              │ │              │
│ PostgreSQL   │ │   Redis      │ │  ChromaDB    │
└──────────────┘ └──────────────┘ └──────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│                ORCHESTRATION LAYER                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Apache Airflow                                      │   │
│  │  - DAG Scheduler                                     │   │
│  │  - Task Executor                                     │   │
│  │  - Workflow Management                               │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Service Communication

1. **Frontend ↔ Backend**: REST API over HTTP
2. **Backend ↔ PostgreSQL**: SQLAlchemy ORM
3. **Backend ↔ Redis**: Redis client (caching)
4. **Backend ↔ ChromaDB**: HTTP API (vector operations)
5. **Backend ↔ OpenRouter**: HTTP API (LLM inference)
6. **Airflow ↔ Backend**: HTTP API (trigger ingestion)

---

## Technology Stack Explained

### Backend Technologies

#### **FastAPI**
- **Why**: Modern, fast Python web framework
- **Features Used**:
  - Automatic OpenAPI documentation
  - Pydantic data validation
  - Async/await support
  - Dependency injection
  - WebSocket support (for streaming)

#### **LangChain**
- **Why**: RAG orchestration framework
- **Components Used**:
  - Document loaders (PDF processing)
  - Text splitters (chunking)
  - Vector stores (ChromaDB integration)
  - Retrievers (similarity search)
  - Chains (RAG pipeline)

#### **PostgreSQL**
- **Why**: Reliable relational database
- **Stores**:
  - User sessions
  - Chat history
  - System metrics
  - Pipeline runs
  - Evaluation results

#### **ChromaDB**
- **Why**: Lightweight vector database
- **Features**:
  - Embedding storage
  - Similarity search
  - Metadata filtering
  - Collection management

#### **Redis**
- **Why**: Fast in-memory cache
- **Use Cases**:
  - Session storage
  - Query result caching
  - Rate limiting
  - Temporary data

#### **Apache Airflow**
- **Why**: Workflow orchestration
- **Features**:
  - Scheduled DAG execution
  - Task dependencies
  - Retry logic
  - Monitoring UI
  - XCom for data passing

### Frontend Technologies

#### **Next.js 14**
- **Why**: Production-ready React framework
- **Features Used**:
  - App Router (file-based routing)
  - Server Components
  - Client Components
  - API Routes
  - Image optimization
  - Font optimization

#### **TypeScript**
- **Why**: Type safety and better DX
- **Benefits**:
  - Compile-time error detection
  - Better IDE support
  - Self-documenting code
  - Refactoring confidence

#### **Tailwind CSS**
- **Why**: Utility-first CSS framework
- **Advantages**:
  - Rapid development
  - Consistent design
  - Small bundle size
  - Responsive design

#### **shadcn/ui**
- **Why**: High-quality component library
- **Components Used**:
  - Button, Input, Card
  - Dialog, Dropdown
  - Tabs, Badge
  - Toast notifications

#### **Zustand**
- **Why**: Lightweight state management
- **Stores**:
  - UI state (sidebar, theme)
  - User preferences
  - Temporary data

#### **TanStack Query**
- **Why**: Server state management
- **Features**:
  - Automatic caching
  - Background refetching
  - Optimistic updates
  - Pagination support

---

## Implementation Details

### RAG Pipeline Implementation

#### **1. Document Ingestion**

```python
# File: backend/app/services/document_service.py

def ingest_document(file_path: str):
    # Step 1: Extract text from PDF
    loader = PyPDFLoader(file_path)
    pages = loader.load()
    
    # Step 2: Split into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = text_splitter.split_documents(pages)
    
    # Step 3: Generate embeddings
    embeddings = embedding_service.embed_documents(
        [chunk.page_content for chunk in chunks]
    )
    
    # Step 4: Store in vector database
    vector_store.add_documents(
        documents=chunks,
        embeddings=embeddings,
        metadatas=[chunk.metadata for chunk in chunks]
    )
```

**Key Decisions**:
- **Chunk Size (500)**: Balance between context and precision
- **Overlap (50)**: Prevents information loss at boundaries
- **Recursive Splitting**: Maintains semantic coherence

#### **2. Query Processing**

```python
# File: backend/app/services/rag_service.py

async def query(question: str, top_k: int = 5):
    # Step 1: Generate query embedding
    query_embedding = embedding_service.embed_query(question)
    
    # Step 2: Similarity search
    results = vector_store.similarity_search(
        query_embedding=query_embedding,
        k=top_k,
        score_threshold=0.3
    )
    
    # Step 3: Build context
    context = "\n\n".join([doc.page_content for doc in results])
    
    # Step 4: Generate prompt
    prompt = f"""Use the following context to answer the question.
    
Context:
{context}

Question: {question}

Answer:"""
    
    # Step 5: LLM generation
    response = await llm_service.generate(prompt)
    
    return {
        "answer": response,
        "sources": results,
        "metadata": {"model": model_name, "latency": latency}
    }
```

**Key Decisions**:
- **Top-K (5)**: Retrieve 5 most relevant chunks
- **Score Threshold (0.3)**: Filter low-quality matches
- **Context Assembly**: Concatenate with double newlines

#### **3. Streaming Responses**

```python
# File: backend/app/api/v1/chat.py

async def stream_response(question: str):
    async for chunk in llm_service.stream(prompt):
        yield f"data: {json.dumps({'content': chunk})}\n\n"
```

**Implementation**:
- Server-Sent Events (SSE)
- Async generators
- Chunk-by-chunk transmission

### Frontend Implementation

#### **Chat Interface**

```typescript
// File: frontend/components/chat/ChatInterface.tsx

export function ChatInterface() {
  const { messages, sendMessage, isLoading } = useChat();
  const [input, setInput] = useState("");
  
  const handleSend = async () => {
    await sendMessage(input);
    setInput("");
  };
  
  return (
    <div className="flex flex-col h-screen">
      <MessageList messages={messages} />
      <MessageInput 
        value={input}
        onChange={setInput}
        onSend={handleSend}
        disabled={isLoading}
      />
    </div>
  );
}
```

**Features**:
- Real-time message updates
- Optimistic UI updates
- Loading states
- Error handling

#### **State Management**

```typescript
// File: frontend/hooks/useChat.ts

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  
  const sendMessage = async (content: string) => {
    // Optimistic update
    const userMessage = { role: "user", content };
    setMessages(prev => [...prev, userMessage]);
    
    setIsLoading(true);
    try {
      const response = await api.chat.query({ message: content });
      setMessages(prev => [...prev, response]);
    } catch (error) {
      // Handle error
    } finally {
      setIsLoading(false);
    }
  };
  
  return { messages, sendMessage, isLoading };
}
```

---

## Data Flow

### Complete Request Flow

```
1. User Types Question
   ↓
2. Frontend: Validate Input
   ↓
3. Frontend: Send POST /api/v1/chat/query
   ↓
4. Backend: Receive Request
   ↓
5. Backend: Check Redis Cache
   ↓ (cache miss)
6. Backend: Generate Query Embedding
   ↓
7. Backend: Search ChromaDB
   ↓
8. Backend: Retrieve Top-K Documents
   ↓
9. Backend: Build Context
   ↓
10. Backend: Call OpenRouter API
    ↓
11. Backend: Stream Response
    ↓
12. Backend: Save to PostgreSQL
    ↓
13. Backend: Cache in Redis
    ↓
14. Frontend: Display Streaming Response
    ↓
15. Frontend: Show Sources
```

### Document Upload Flow

```
1. User Uploads PDF
   ↓
2. Frontend: Validate File (type, size)
   ↓
3. Frontend: POST /api/v1/upload/file
   ↓
4. Backend: Save to /app/data/uploads/
   ↓
5. Backend: Return Success
   ↓
6. Airflow: Detect New File (5 min interval)
   ↓
7. Airflow: Trigger Ingestion DAG
   ↓
8. Airflow Task 1: Extract Text
   ↓
9. Airflow Task 2: Chunk Text
   ↓
10. Airflow Task 3: Generate Embeddings
    ↓
11. Airflow Task 4: Store in ChromaDB
    ↓
12. Airflow Task 5: Move to Processed
    ↓
13. Airflow Task 6: Send Notification
```

---

## Key Components

### 1. RAG Service

**Purpose**: Orchestrates the entire RAG pipeline

**Responsibilities**:
- Query embedding generation
- Vector similarity search
- Context assembly
- LLM prompt construction
- Response generation
- Metrics collection

**Key Methods**:
- `query()`: Main RAG pipeline
- `search_documents()`: Vector search
- `generate_response()`: LLM generation

### 2. LLM Service

**Purpose**: Manages LLM interactions

**Features**:
- Multi-model support
- Streaming responses
- Token counting
- Error handling
- Retry logic

**Supported Models**:
- Llama 3 (8B)
- Mistral (7B)
- Qwen 2 (7B)
- Phi-3 Mini
- DeepSeek Chat

### 3. Embedding Service

**Purpose**: Generates vector embeddings

**Model**: `openai/text-embedding-3-small`
- Dimension: 1536
- Context: 8K tokens
- Speed: ~100ms per request

**Methods**:
- `embed_query()`: Single query embedding
- `embed_documents()`: Batch document embeddings

### 4. Vector Store

**Purpose**: Manages ChromaDB operations

**Operations**:
- `add_documents()`: Store embeddings
- `similarity_search()`: Find similar docs
- `delete_collection()`: Clear data
- `get_collection()`: Retrieve metadata

**Configuration**:
- Distance metric: Cosine similarity
- Persistence: Disk-based
- Collections: One per user/project

### 5. Evaluation Service

**Purpose**: Measures RAG quality with RAGAS

**Metrics**:
- **Faithfulness**: Answer accuracy
- **Answer Relevancy**: Response relevance
- **Context Precision**: Retrieval quality
- **Context Recall**: Information completeness

**Implementation**:
```python
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall
)

results = evaluate(
    dataset=evaluation_dataset,
    metrics=[
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall
    ]
)
```

---

## Design Decisions

### Why RAG Instead of Fine-Tuning?

**Advantages of RAG**:
1. ✅ No training required
2. ✅ Easy to update (just add documents)
3. ✅ Source attribution
4. ✅ Lower cost
5. ✅ Works with any LLM

**When to Use Fine-Tuning**:
- Domain-specific language
- Consistent style/tone
- No need for citations
- Static knowledge

### Why ChromaDB?

**Alternatives Considered**:
- Pinecone (cloud-only, paid)
- Weaviate (complex setup)
- Milvus (heavy resource usage)
- FAISS (no metadata support)

**ChromaDB Wins**:
- ✅ Lightweight
- ✅ Easy setup
- ✅ Good performance
- ✅ Metadata filtering
- ✅ Python-native

### Why OpenRouter?

**Benefits**:
1. Single API for multiple models
2. Free tier available
3. No model hosting required
4. Automatic failover
5. Usage analytics

**Alternative**: Self-hosted Ollama
- Pros: Free, private, offline
- Cons: Requires GPU, slower, limited models

### Why Next.js App Router?

**Benefits**:
1. Server Components (better performance)
2. Streaming SSR
3. Built-in API routes
4. File-based routing
5. Image optimization

**Alternative**: Pages Router
- Simpler but less powerful
- No Server Components
- Older architecture

---

## Performance Optimizations

### 1. Caching Strategy

```python
# Redis caching for queries
@cache(ttl=3600)  # 1 hour
async def query(question: str):
    # Expensive RAG pipeline
    pass
```

**Cache Layers**:
- **L1**: In-memory (Python dict)
- **L2**: Redis (shared across instances)
- **L3**: Database (persistent)

### 2. Database Indexing

```sql
-- PostgreSQL indexes
CREATE INDEX idx_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX idx_messages_session_id ON chat_messages(session_id);
CREATE INDEX idx_documents_created_at ON documents(created_at);
```

### 3. Connection Pooling

```python
# SQLAlchemy connection pool
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True
)
```

### 4. Batch Processing

```python
# Batch embedding generation
embeddings = embedding_service.embed_documents(
    documents=chunks,  # Process 100 at a time
    batch_size=100
)
```

### 5. Frontend Optimizations

- **Code Splitting**: Dynamic imports
- **Image Optimization**: Next.js Image component
- **Font Optimization**: next/font
- **Lazy Loading**: React.lazy()
- **Memoization**: useMemo, useCallback

---

## Security Considerations

### 1. API Security

```python
# Rate limiting
@limiter.limit("10/minute")
async def chat_query():
    pass

# Input validation
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4096)
```

### 2. Data Protection

- Environment variables for secrets
- No hardcoded credentials
- Encrypted database connections
- HTTPS in production

### 3. File Upload Security

```python
# Validate file type
ALLOWED_EXTENSIONS = {".pdf"}
if not file.filename.endswith(tuple(ALLOWED_EXTENSIONS)):
    raise HTTPException(400, "Only PDF files allowed")

# Validate file size
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
if file.size > MAX_FILE_SIZE:
    raise HTTPException(400, "File too large")

# Sanitize filename
safe_filename = secure_filename(file.filename)
```

### 4. SQL Injection Prevention

- SQLAlchemy ORM (parameterized queries)
- No raw SQL execution
- Input validation with Pydantic

---

## Troubleshooting Guide

### Common Issues

#### **1. ChromaDB Connection Error**

**Symptom**: `Connection refused to chromadb:8000`

**Solution**:
```bash
# Check if ChromaDB is running
docker ps | grep chromadb

# Restart ChromaDB
docker compose restart chromadb

# Check logs
docker logs rag-chromadb
```

#### **2. OpenRouter API Error**

**Symptom**: `401 Unauthorized`

**Solution**:
```bash
# Verify API key
echo $OPENROUTER_API_KEY

# Test API key
curl https://openrouter.ai/api/v1/models \
  -H "Authorization: Bearer $OPENROUTER_API_KEY"
```

#### **3. Slow Query Performance**

**Symptom**: Queries take >10 seconds

**Solutions**:
1. Reduce `top_k` parameter
2. Increase `score_threshold`
3. Check ChromaDB index
4. Enable Redis caching
5. Use faster embedding model

#### **4. Out of Memory**

**Symptom**: Container crashes with OOM

**Solutions**:
```yaml
# docker-compose.yml
services:
  backend:
    mem_limit: 2g
    mem_reservation: 1g
```

#### **5. Airflow DAG Not Running**

**Symptom**: Files not being processed

**Solutions**:
```bash
# Check Airflow scheduler
docker logs rag-airflow-scheduler

# Manually trigger DAG
docker exec rag-airflow-scheduler \
  airflow dags trigger document_ingestion_pipeline

# Check DAG status
docker exec rag-airflow-webserver \
  airflow dags list
```

---

## Maintenance

### Regular Tasks

**Daily**:
- Monitor error logs
- Check disk space
- Verify backups

**Weekly**:
- Review metrics
- Update dependencies
- Clean old data

**Monthly**:
- Security updates
- Performance tuning
- Cost optimization

### Backup Strategy

```bash
# Backup PostgreSQL
docker exec rag-postgres pg_dump -U raguser ragdb > backup.sql

# Backup ChromaDB
tar -czf chroma_backup.tar.gz data/chroma/

# Backup uploads
tar -czf uploads_backup.tar.gz data/uploads/
```

---

## Future Enhancements

### Planned Features

1. **Authentication & Authorization**
   - JWT tokens
   - User management
   - Role-based access

2. **Advanced RAG**
   - Hybrid search (keyword + semantic)
   - Re-ranking
   - Query expansion

3. **Multi-tenancy**
   - Separate collections per user
   - Resource isolation
   - Usage quotas

4. **Enhanced UI**
   - Voice input
   - Document preview
   - Citation highlighting

5. **Analytics**
   - User behavior tracking
   - A/B testing
   - Conversion funnels

---

## Conclusion

This system demonstrates production-ready ML Engineering skills including:

- ✅ Full-stack development (Python + TypeScript)
- ✅ Microservices architecture
- ✅ RAG implementation
- ✅ LLM integration
- ✅ Vector databases
- ✅ Workflow orchestration
- ✅ Quality evaluation
- ✅ Docker deployment
- ✅ API design
- ✅ Modern frontend development

The codebase is well-structured, documented, and follows best practices for maintainability and scalability.
