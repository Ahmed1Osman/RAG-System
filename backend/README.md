# RAG Portfolio Backend

FastAPI backend for the RAG (Retrieval-Augmented Generation) Portfolio system.

## Overview

This backend provides:
- 📄 PDF document ingestion and processing
- 🔍 Semantic search with vector embeddings
- 💬 Context-aware chat responses using RAG
- 📊 Performance metrics and optional RAGAS evaluation
- 🔄 Automated data pipelines with Airflow

## Tech Stack

- **Framework:** FastAPI (Python 3.11+)
- **RAG Framework:** LangChain
- **LLM:** Ollama (local) / OpenAI GPT-4o-mini (production)
- **Embeddings:** sentence-transformers (all-MiniLM-L6-v2)
- **Vector Database:** ChromaDB
- **SQL Database:** PostgreSQL
- **Redis:** configured for future caching, not used yet
- **Orchestration:** Apache Airflow
- **Evaluation:** RAGAS framework (optional; included in `requirements-minimal.txt`)

## Project Structure

```
backend/
├── app/
│   ├── api/           # API endpoints
│   │   └── v1/        # API version 1
│   ├── core/          # Core configuration
│   ├── db/            # Database models and sessions
│   ├── schemas/       # Pydantic schemas
│   ├── services/      # Business logic
│   └── utils/         # Utility functions
├── airflow/           # Airflow DAGs
├── alembic/           # Database migrations
├── tests/             # Test suite
└── requirements.txt   # Python dependencies
```

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Ollama (for local LLM) or OpenAI API key

### Installation

1. **Clone and navigate to backend:**
   ```bash
   cd backend
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

5. **Start PostgreSQL:**
   ```bash
   # Using Docker
   docker run -d --name postgres -p 5432:5432 \
     -e POSTGRES_USER=raguser \
     -e POSTGRES_PASSWORD=ragpassword \
     -e POSTGRES_DB=ragdb \
     postgres:15
   ```

6. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

7. **Start the server:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

8. **Access the API:**
   - API Docs: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

## API Endpoints

### Chat
- `POST /api/v1/chat/query` - Process a RAG query
- `POST /api/v1/chat/query/stream` - Streaming RAG query
- `POST /api/v1/chat/sessions` - Create chat session
- `GET /api/v1/chat/sessions` - List sessions
- `GET /api/v1/chat/sessions/{id}` - Get session with messages

### Documents
- `POST /api/v1/documents/upload` - Upload PDF document
- `GET /api/v1/documents` - List documents
- `GET /api/v1/documents/{id}` - Get document details
- `DELETE /api/v1/documents/{id}` - Delete document
- `POST /api/v1/documents/search` - Semantic search

### Metrics
- `GET /api/v1/metrics/system` - System metrics
- `GET /api/v1/metrics/dashboard` - Complete dashboard
- `POST /api/v1/metrics/evaluate` - Evaluate response
- `GET /api/v1/metrics/evaluations` - List evaluations

### Pipeline
- `GET /api/v1/pipeline/status` - Pipeline status
- `POST /api/v1/pipeline/trigger/ingestion` - Trigger ingestion
- `POST /api/v1/pipeline/trigger/reindex` - Reindex all documents

## Configuration

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Environment mode | `development` |
| `POSTGRES_SERVER` | PostgreSQL host | `localhost` |
| `REDIS_HOST` | Redis host (not used yet) | `localhost` |
| `OPENAI_API_KEY` | OpenAI API key | - |
| `USE_LOCAL_LLM` | Use Ollama instead of OpenAI | `true` |
| `RAG_CHUNK_SIZE` | Text chunk size | `1000` |
| `RAG_TOP_K` | Documents to retrieve | `5` |

See `.env.example` for all options.

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api.py -v
```

### Code Quality

```bash
# Format code
black app tests
isort app tests

# Lint
flake8 app tests

# Type check
mypy app
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Docker

### Build Image

```bash
docker build -t rag-backend .
```

### Run Container

```bash
docker run -d -p 8000:8000 \
  --env-file .env \
  rag-backend
```

## Adding Documents

1. Place PDF files in `data/raw/` directory
2. Trigger ingestion via API:
   ```bash
   curl -X POST http://localhost:8000/api/v1/pipeline/trigger/ingestion
   ```
3. Or upload via API:
   ```bash
   curl -X POST -F "file=@resume.pdf" \
     http://localhost:8000/api/v1/documents/upload
   ```

## Monitoring

- **Metrics:** `/metrics` (Prometheus format)
- **Health:** `/health`
- **Readiness:** `/health/ready`

## License

MIT License - See LICENSE file for details.
