# 🤖 Intelligent RAG System with Multi-Model Support

<div align="center">

![RAG System Demo](docs/images/chat-interface.png)

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Apache Airflow](https://img.shields.io/badge/Airflow-017CEE?style=for-the-badge&logo=apache-airflow&logoColor=white)](https://airflow.apache.org/)

**A Retrieval-Augmented Generation (RAG) application with automated document processing, multi-model LLM support, and optional RAGAS evaluation.**

[Features](#-key-features) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [Documentation](#-documentation) • [Demo](#-demo)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [API Documentation](#-api-documentation)
- [Configuration](#-configuration)
- [Monitoring & Evaluation](#-monitoring--evaluation)
- [Development](#-development)
- [Deployment](#-deployment)
- [Contributing](#-contributing)

---

## 🎯 Overview

This project is a **RAG (Retrieval-Augmented Generation) application** that answers questions over your documents and shows the sources behind each answer. It includes an automated document ingestion pipeline, a streaming chat interface, and a dashboard with system metrics.

### What Makes This Special?

- 🔄 **Automated Workflows**: Apache Airflow orchestrates document ingestion pipelines
- 🎨 **Beautiful UI**: Modern, responsive chat interface with real-time streaming
- 🔀 **Multi-Model Support**: Switch between 5+ free LLM models on-the-fly
- 📊 **Quality Metrics**: Optional RAGAS evaluation of individual answers
- 🐳 **Containerized**: The full stack runs with Docker Compose
- 🗄️ **Persistent**: Chat history, documents, and evaluations stored in PostgreSQL
- 📈 **Observable**: Built-in monitoring and evaluation dashboards

---

## ✨ Key Features

### 🤖 **Intelligent Chat System**
- Real-time streaming responses with typing indicators
- Context-aware conversations with chat history
- Source attribution showing which documents were used
- Model switching (Llama 3, Mistral, Qwen, DeepSeek, etc.)
- Response latency tracking

### 📄 **Document Processing**
- Automated PDF ingestion via Apache Airflow
- Drag-and-drop file upload interface
- Text extraction and intelligent chunking
- Vector embeddings with OpenRouter API
- ChromaDB for efficient similarity search

### 📊 **Evaluation & Monitoring**
- **RAGAS Metrics (optional)**: Faithfulness, Answer Relevancy, Context Precision, Context Recall
- Real-time system metrics dashboard
- Pipeline execution tracking
- Performance analytics and visualizations

### 🔧 **Developer Experience**
- Comprehensive API documentation (OpenAPI/Swagger)
- Type-safe TypeScript frontend
- Hot-reload for rapid development
- Extensive logging and error handling
- Database migrations with Alembic

---

## 🛠 Tech Stack

### **Backend**
| Technology | Purpose | Version |
|------------|---------|---------|
| **FastAPI** | REST API Framework | Latest |
| **Python** | Core Language | 3.11+ |
| **LangChain** | RAG Orchestration | Latest |
| **OpenRouter** | Multi-Model LLM Access | API |
| **ChromaDB** | Vector Database | Latest |
| **PostgreSQL** | Relational Database | 15 |
| **Redis** | Included in Docker Compose for future caching; not used yet | 7 |
| **Apache Airflow** | Workflow Orchestration | 2.8.0 |
| **SQLAlchemy** | ORM | 2.0+ |
| **Pydantic** | Data Validation | 2.0+ |
| **RAGAS** | RAG Evaluation (optional) | 0.1.7 |

### **Frontend**
| Technology | Purpose | Version |
|------------|---------|---------|
| **Next.js** | React Framework | 14 (App Router) |
| **TypeScript** | Type Safety | 5.0+ |
| **Tailwind CSS** | Styling | 3.0+ |
| **shadcn/ui** | Component Library | Latest |
| **Zustand** | State Management | Latest |
| **TanStack Query** | Data Fetching | Latest |
| **Framer Motion** | Animations | Latest |
| **Lucide Icons** | Icon System | Latest |

### **Infrastructure**
| Technology | Purpose |
|------------|---------|
| **Docker** | Containerization |
| **Docker Compose** | Multi-Container Orchestration |

---

## 🏗 Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Next.js Frontend (Port 3000)                            │   │
│  │  - Chat Interface  - Dashboard  - Upload  - Pipeline    │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST API
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND SERVICES                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  FastAPI Backend (Port 8000)                             │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐         │   │
│  │  │ Chat API   │  │ Upload API │  │ Pipeline   │         │   │
│  │  └────────────┘  └────────────┘  └────────────┘         │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐         │   │
│  │  │ RAG Service│  │ LLM Service│  │ Embedding  │         │   │
│  │  └────────────┘  └────────────┘  └────────────┘         │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│  PostgreSQL  │   │   ChromaDB   │   │    Redis     │
│  (Port 5432) │   │  (Port 8001) │   │  (Port 6379) │
│              │   │              │   │              │
│  - Documents │   │  - Vectors   │   │  - Not used  │
│  - Sessions  │   │  - Embeddings│   │    yet       │
│  - Metrics   │   │  - Documents │   │              │
└──────────────┘   └──────────────┘   └──────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│              APACHE AIRFLOW (Port 8080)                          │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Document Ingestion DAG (Every 5 minutes)                │   │
│  │  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐      │   │
│  │  │ Scan │→ │Extract│→ │ Chunk│→ │Embed │→ │Store │      │   │
│  │  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘      │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SERVICES                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  OpenRouter API                                          │   │
│  │  - LLM Models (Llama 3, Mistral, Qwen, etc.)           │   │
│  │  - Embeddings (text-embedding-3-small)                  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### RAG Pipeline Flow

```
1. Document Upload
   ↓
2. Text Extraction (PyPDF2)
   ↓
3. Chunking (500 chars, 50 overlap)
   ↓
4. Embedding Generation (OpenRouter)
   ↓
5. Vector Storage (ChromaDB)
   ↓
6. Query Processing
   ↓
7. Similarity Search (Top-K retrieval)
   ↓
8. Context Assembly
   ↓
9. LLM Generation (with context)
   ↓
10. Response Streaming
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker** & **Docker Compose** (v2.0+)
- **OpenRouter API Key** ([Get one free](https://openrouter.ai/))
- 4GB+ RAM available
- 10GB+ disk space

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Ahmed1Osman/RAG-System.git
cd RAG-System

# 2. Create environment file
cat > backend/.env << EOF
# OpenRouter API Configuration
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Database Configuration
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb

# Redis Configuration (not used by the application yet)
REDIS_HOST=redis
REDIS_PORT=6379

# Application Settings
ENVIRONMENT=production
DEBUG=false
EOF

# 3. Start all services
docker compose up -d

# 4. Wait for services to initialize (30-60 seconds)
docker compose logs -f

# 5. Access the application
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
# Airflow: http://localhost:8080 (admin/admin)
```

### First Steps

1. **Upload Documents**
   - Navigate to http://localhost:3000/upload
   - Drag and drop your PDF files
   - Wait 5 minutes for Airflow to process them

2. **Start Chatting**
   - Go to http://localhost:3000
   - Ask questions about your documents
   - Try different models from the dropdown

3. **Monitor System**
   - Check dashboard at http://localhost:3000/dashboard
   - View Airflow pipelines at http://localhost:8080
   - Explore API at http://localhost:8000/docs

---

## 📁 Project Structure

```
rag-portfolio/
├── 📂 backend/                    # Python FastAPI Backend
│   ├── 📂 app/
│   │   ├── 📂 api/v1/            # REST API Endpoints
│   │   │   ├── chat.py           # Chat endpoints
│   │   │   ├── documents.py      # Document management
│   │   │   ├── metrics.py        # Metrics & evaluation
│   │   │   ├── pipeline.py       # Pipeline control
│   │   │   ├── upload.py         # File upload
│   │   │   └── router.py         # API router
│   │   ├── 📂 core/              # Core Configuration
│   │   │   ├── config.py         # Settings management
│   │   │   ├── logging.py        # Logging setup
│   │   │   └── security.py       # Security utilities
│   │   ├── 📂 db/                # Database Layer
│   │   │   ├── models.py         # SQLAlchemy models
│   │   │   ├── session.py        # DB session management
│   │   │   └── vector_store.py   # ChromaDB interface
│   │   ├── 📂 schemas/           # Pydantic Schemas
│   │   │   ├── chat.py           # Chat request/response
│   │   │   ├── documents.py      # Document schemas
│   │   │   ├── metrics.py        # Metrics schemas
│   │   │   └── upload.py         # Upload schemas
│   │   ├── 📂 services/          # Business Logic
│   │   │   ├── rag_service.py    # RAG orchestration
│   │   │   ├── llm_service.py    # LLM integration
│   │   │   ├── embedding_service.py  # Embeddings
│   │   │   ├── evaluation_service.py # RAGAS evaluation
│   │   │   └── document_service.py   # Document processing
│   │   └── main.py               # Application entry point
│   ├── 📂 alembic/               # Database Migrations
│   ├── 📂 tests/                 # Test Suite
│   ├── requirements.txt          # Python dependencies
│   ├── requirements-minimal.txt  # Minimal dependencies
│   └── Dockerfile                # Backend container
│
├── 📂 frontend/                   # Next.js Frontend
│   ├── 📂 app/                   # Next.js App Router
│   │   ├── page.tsx              # Home/Chat page
│   │   ├── dashboard/            # Dashboard page
│   │   ├── upload/               # Upload page
│   │   ├── pipeline/             # Pipeline page
│   │   └── layout.tsx            # Root layout
│   ├── 📂 components/            # React Components
│   │   ├── 📂 chat/              # Chat components
│   │   │   ├── ChatInterface.tsx # Main chat UI
│   │   │   ├── Message.tsx       # Message display
│   │   │   ├── MessageInput.tsx  # Input field
│   │   │   └── ModelSelector.tsx # Model switcher
│   │   ├── 📂 layout/            # Layout components
│   │   │   ├── Header.tsx        # Top navigation
│   │   │   └── Sidebar.tsx       # Side navigation
│   │   ├── 📂 upload/            # Upload components
│   │   │   └── FileUpload.tsx    # File upload UI
│   │   └── 📂 evaluation/        # Evaluation components
│   │       └── EvaluationPanel.tsx
│   ├── 📂 hooks/                 # Custom React Hooks
│   │   ├── useChat.ts            # Chat state management
│   │   └── useMetrics.ts         # Metrics fetching
│   ├── 📂 lib/                   # Utilities
│   │   ├── api.ts                # API client
│   │   ├── constants.ts          # App constants
│   │   ├── store.ts              # Zustand store
│   │   └── utils.ts              # Helper functions
│   ├── 📂 types/                 # TypeScript Types
│   │   ├── api.ts                # API types
│   │   └── chat.ts               # Chat types
│   ├── package.json              # Node dependencies
│   └── Dockerfile                # Frontend container
│
├── 📂 airflow/                    # Apache Airflow
│   ├── 📂 dags/                  # Airflow DAGs
│   │   └── document_ingestion_dag.py  # Document processing
│   ├── requirements.txt          # Airflow dependencies
│   └── Dockerfile                # Airflow container
│
├── 📂 data/                       # Data Storage
│   ├── 📂 uploads/               # Uploaded PDFs
│   ├── 📂 processed/             # Processed files
│   └── 📂 chroma/                # ChromaDB data
│
├── 📂 docs/                       # Documentation
│   ├── 📂 images/                # Screenshots
│   ├── PROJECT_SUMMARY.md        # Project summary
│   ├── QUICK_START.md            # Short overview and setup
│   └── SYSTEM_DOCUMENTATION.md   # System overview
│
├── AIRFLOW_GUIDE.md               # Airflow documentation
├── docker-compose.yml             # Docker orchestration
├── .env.example                   # Environment template
├── .gitignore                     # Git ignore rules
└── README.md                      # This file
```

---

## 📚 API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
Currently no authentication required (add JWT for production)

### Endpoints

#### **Chat API**

```http
POST /chat/query
Content-Type: application/json

{
  "message": "What is my name?",
  "session_id": "uuid",
  "model": "meta-llama/llama-3-8b-instruct"  // Optional
}

Response:
{
  "response": "Your name is Ahmed Othman.",
  "sources": [
    {
      "content": "Ahmed Othman - Software Engineer",
      "metadata": {"page": 1, "source": "resume.pdf"}
    }
  ],
  "metrics": {
    "model": "meta-llama/llama-3-8b-instruct",
    "latency_ms": 2952,
    "tokens_used": 450
  }
}
```

#### **Upload API**

```http
POST /upload/file
Content-Type: multipart/form-data

file: resume.pdf

Response:
{
  "upload_id": "uuid",
  "filename": "resume.pdf",
  "status": "pending",
  "message": "File uploaded successfully. Airflow will process it within 5 minutes."
}
```

#### **Metrics API**

```http
GET /metrics/system

Response:
{
  "total_documents": 5,
  "total_chunks": 150,
  "total_embeddings": 150,
  "total_chat_sessions": 8,
  "total_messages": 42,
  "average_response_time_ms": 2500,
  "vector_store_size_mb": null
}
```

#### **Evaluation API**

```http
POST /metrics/evaluate
Content-Type: application/json

{
  "query": "What is my experience?",
  "response": "You have 5 years of experience...",
  "contexts": ["Ahmed has 5 years..."],
  "ground_truth": "5 years of experience"  // Optional
}

Response:
{
  "faithfulness": 0.95,
  "answer_relevancy": 0.92,
  "context_precision": 0.88,
  "context_recall": 0.90
}
```

### Interactive API Docs

Visit http://localhost:8000/docs for full Swagger UI documentation with:
- Try-it-out functionality
- Request/response examples
- Schema definitions
- Authentication flows

---

## ⚙️ Configuration

### Environment Variables

#### **Backend Configuration**

```bash
# OpenRouter API (Required)
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Database
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb

# Redis (not used by the application yet)
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=

# ChromaDB
CHROMA_HOST=chromadb
CHROMA_PORT=8000

# Application
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# RAG Configuration
RAG_CHUNK_SIZE=500
RAG_CHUNK_OVERLAP=50
RAG_TOP_K=5
RAG_SCORE_THRESHOLD=0.3

# LLM Configuration
DEFAULT_LLM_MODEL=meta-llama/llama-3-8b-instruct
DEFAULT_EMBEDDING_MODEL=openai/text-embedding-3-small
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=2000
```

#### **Frontend Configuration**

```bash
# API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# App Configuration
NEXT_PUBLIC_APP_NAME=RAG Portfolio
NEXT_PUBLIC_APP_VERSION=1.0.0
```

### Model Options

Available LLM models (via OpenRouter):

| Model | Provider | Context | Speed | Cost |
|-------|----------|---------|-------|------|
| `meta-llama/llama-3-8b-instruct` | Meta | 8K | Fast | Free |
| `mistralai/mistral-7b-instruct` | Mistral | 8K | Fast | Free |
| `qwen/qwen-2-7b-instruct` | Alibaba | 32K | Fast | Free |
| `microsoft/phi-3-mini-128k-instruct` | Microsoft | 128K | Medium | Free |
| `deepseek/deepseek-chat` | DeepSeek | 64K | Medium | Free |

---

## 📊 Monitoring & Evaluation

### RAGAS Metrics

Answers can be scored with the RAGAS framework from the dashboard or `POST /metrics/evaluate`. This needs the `ragas` package (installed by `requirements-minimal.txt`, which the Docker image uses) and an OpenAI or OpenRouter API key. Context Precision and Context Recall also need a `ground_truth` answer.

If evaluation can't run, the API returns `"status": "unavailable"` with the reason and no scores.

No benchmark results are published for this project yet.

#### **Faithfulness** (0-1)
Measures if the answer is factually consistent with the retrieved context.
- **High (>0.9)**: Answer is fully grounded in context
- **Medium (0.7-0.9)**: Mostly accurate with minor hallucinations
- **Low (<0.7)**: Significant hallucinations

#### **Answer Relevancy** (0-1)
Measures how relevant the answer is to the question.
- **High (>0.9)**: Directly answers the question
- **Medium (0.7-0.9)**: Partially relevant
- **Low (<0.7)**: Off-topic or incomplete

#### **Context Precision** (0-1)
Measures if retrieved contexts are relevant to the question.
- **High (>0.9)**: All contexts are relevant
- **Medium (0.7-0.9)**: Most contexts are relevant
- **Low (<0.7)**: Many irrelevant contexts

#### **Context Recall** (0-1)
Measures if all necessary information was retrieved.
- **High (>0.9)**: All needed information retrieved
- **Medium (0.7-0.9)**: Most information retrieved
- **Low (<0.7)**: Missing key information

### System Metrics

Monitor via Dashboard (http://localhost:3000/dashboard):

- **Query Performance**: Latency, throughput, error rates
- **Document Stats**: Total docs, chunks, embeddings
- **Pipeline Status**: Last run, success rate, processing time
- **Model Usage**: Requests per model, average latency

---

## 💻 Development

### Local Development Setup

#### **Backend**

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up database
alembic upgrade head

# Run development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### **Frontend**

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Type checking
npm run type-check

# Linting
npm run lint
```

### Testing

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=app --cov-report=html

# Frontend checks (there are no frontend tests yet)
cd frontend
npm run lint
npm run type-check
```

### Code Quality

```bash
# Backend
black app/          # Format code
isort app/          # Sort imports
flake8 app/         # Lint
mypy app/           # Type check

# Frontend
npm run lint        # ESLint
npm run type-check  # TypeScript
```

---

## 🚢 Deployment

### Docker Build

```bash
# Build all services
docker compose build

# Start all services
docker compose up -d

# View logs
docker compose logs -f

# Stop services
docker compose down
```

### Environment-Specific Configs

```bash
# Development
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
```

### Scaling

```bash
# Scale backend instances
docker compose up -d --scale backend=3

# Scale Airflow workers
docker compose up -d --scale airflow-worker=2
```

---

## 📖 Documentation

Guides:

- **[AIRFLOW_GUIDE.md](AIRFLOW_GUIDE.md)** - Complete Airflow workflow documentation
- **[SYSTEM_DOCUMENTATION.md](docs/SYSTEM_DOCUMENTATION.md)** - Full system architecture and design
- **[QUICK_START.md](docs/QUICK_START.md)** - Short overview and setup

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Contribution Guidelines

- Follow existing code style
- Add tests for new features
- Update documentation
- Ensure all tests pass
- Keep commits atomic and well-described

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **[LangChain](https://langchain.com/)** - RAG framework and orchestration
- **[OpenRouter](https://openrouter.ai/)** - Unified LLM API access
- **[ChromaDB](https://www.trychroma.com/)** - Vector database
- **[FastAPI](https://fastapi.tiangolo.com/)** - Modern Python web framework
- **[Next.js](https://nextjs.org/)** - React framework
- **[shadcn/ui](https://ui.shadcn.com/)** - Beautiful UI components
- **[Apache Airflow](https://airflow.apache.org/)** - Workflow orchestration
- **[RAGAS](https://docs.ragas.io/)** - RAG evaluation framework

---

## 📞 Contact

**Ahmed Othman**
- GitHub: [@Ahmed1Osman](https://github.com/Ahmed1Osman)
- LinkedIn: [LinkedIn](https://www.linkedin.com/in/ahmed-othman-a38805232/)
- Email: ahmedothman1752@gmail.com

---

<div align="center">

**⭐ Star this repo if you find it helpful!**

Made with ❤️ by Ahmed Othman

</div>
