# CV Screening Automation System

AI-powered backend service for automating initial candidate screening using LLM evaluation, RAG (Retrieval-Augmented Generation), and async job processing.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Usage](#api-usage)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

This system automates the initial screening of job applications by:
1. Accepting candidate CV and project report (PDFs)
2. Evaluating them against job requirements using AI
3. Producing structured evaluation reports with scores and feedback

The evaluation uses:
- **RAG (Retrieval-Augmented Generation)** to retrieve relevant context from reference documents
- **LLM Chaining** for multi-stage evaluation (CV → Project → Summary)
- **Async Processing** with Celery for non-blocking operations
- **Vector Database** (ChromaDB) for semantic search

---

## Features

### Core Features
-  **Document Upload API** - Upload CV and project PDFs
-  **Async Evaluation Pipeline** - Non-blocking AI-powered evaluation
-  **RAG Context Retrieval** - Semantic search from reference documents
-  **LLM Chaining** - Sequential evaluation stages
-  **Job Status Tracking** - Real-time status polling
-  **Structured Scoring** - Weighted parameter-based evaluation

### Technical Features
-  **FastAPI** - Modern, fast async Python web framework
-  **Celery + Redis** - Distributed task queue
-  **PostgreSQL** - Reliable data persistence
-  **ChromaDB** - Vector database for RAG
-  **Multi-LLM Support** - Replicate (primary) + OpenRouter (backup) with auto-fallback
-  **Error Handling** - Retry logic with exponential backoff
-  **OpenAPI Docs** - Auto-generated API documentation

---

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTP
       ▼
┌──────────────────────┐
│  FastAPI (API Layer) │
│  - /upload           │
│  - /evaluate         │
│  - /result/{id}      │
└──────┬───────────────┘
       │
       ├─── PostgreSQL (Jobs, Documents, Results)
       │
       ├─── Redis (Queue, Cache)
       │
       ▼
┌──────────────────────┐
│  Celery Workers      │
│  - Parse PDFs        │
│  - RAG Retrieval     │
│  - LLM Evaluation    │
└──────┬───────────────┘
       │
       ├─── ChromaDB (Vector Store)
       │
       └─── Replicate/OpenRouter API (LLM with fallback)
```

---

## Prerequisites

### System Requirements
- **OS:** Linux, macOS, or Windows (WSL recommended)
- **Python:** 3.11 or higher
- **RAM:** 4GB minimum, 8GB recommended
- **Disk:** 2GB free space

### Required Services
- **PostgreSQL:** 15+ (for data persistence)
- **Redis:** 7+ (for queue and cache)

### API Keys
- **Replicate API Token** (Primary LLM)
  - Get from: https://replicate.com/account/api-tokens
  - Free tier: $5-10 credits monthly
  
- **OpenRouter API Key** (Backup LLM)
  - Get from: https://openrouter.ai/keys
  - Pay-as-you-go pricing, top up $5-10 for testing

---

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/cv-screening.git
cd cv-screening
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Core Dependencies:**
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
celery==5.3.4
redis==5.0.1
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pydantic==2.5.0
pydantic-settings==2.1.0
python-multipart==0.0.6
chromadb==0.4.18
replicate==0.22.0
openai==1.3.7
sentence-transformers==2.2.2
pypdf2==3.0.1
pdfplumber==0.10.3
python-dotenv==1.0.0
```

### 4. Install PostgreSQL

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

**macOS (via Homebrew):**
```bash
brew install postgresql@15
brew services start postgresql@15
```

**Windows:**
- Download from: https://www.postgresql.org/download/windows/
- Install and start service

### 5. Install Redis

**Ubuntu/Debian:**
```bash
sudo apt install redis-server
sudo systemctl start redis
```

**macOS:**
```bash
brew install redis
brew services start redis
```

**Windows:**
- Download from: https://github.com/microsoftarchive/redis/releases
- Or use WSL

### 6. Create Database

```bash
# Connect to PostgreSQL
sudo -u postgres psql

# Create database and user
CREATE DATABASE cv_screening;
CREATE USER cv_screening_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE cv_screening TO cv_screening_user;
\q
```

### 7. Setup Environment Variables

Create `.env` file in project root:

```bash
cp .env.example .env
```

Edit `.env`:
```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=True

# Database
DATABASE_URL=postgresql://cv_screening_user:your_secure_password@localhost:5432/cv_screening

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# LLM Configuration - Primary (Replicate)
REPLICATE_API_TOKEN=r8_your-replicate-token-here
REPLICATE_MODEL=meta/meta-llama-3.1-70b-instruct

# LLM Configuration - Backup (OpenRouter)
OPENROUTER_API_KEY=sk-or-v1-your-openrouter-key-here
OPENROUTER_MODEL=meta-llama/llama-3.1-70b-instruct

# LLM Fallback Strategy
LLM_PROVIDER_PRIORITY=replicate,openrouter
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=2000
LLM_TIMEOUT=60

# Embeddings (Local, Free)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# RAG
CHROMA_DB_PATH=./data/chromadb
RAG_TOP_K=5
RAG_SIMILARITY_THRESHOLD=0.75

# File Storage
UPLOAD_DIR=./data/uploads
REFERENCE_DOCS_DIR=./data/reference_docs
MAX_FILE_SIZE=10485760

# Logging
LOG_LEVEL=INFO
LOG_FILE=./data/logs/app.log
```

### 8. Initialize Database

```bash
# Run migrations
python scripts/init_db.py
```

### 9. Ingest Reference Documents

Place reference documents in `data/reference_docs/`:
- `job_descriptions/` - Job requirement PDFs
- `case_study_brief.pdf` - Case study document
- `cv_rubric.pdf` - CV scoring rubric
- `project_rubric.pdf` - Project scoring rubric

Then run:
```bash
python scripts/ingest_reference_docs.py
```

---

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `API_HOST` | API host address | `0.0.0.0` | No |
| `API_PORT` | API port | `8000` | No |
| `DATABASE_URL` | PostgreSQL connection string | - | Yes |
| `REDIS_URL` | Redis connection string | - | Yes |
| `REPLICATE_API_TOKEN` | Replicate API token | - | Yes |
| `OPENROUTER_API_KEY` | OpenRouter API key | - | Yes |
| `REPLICATE_MODEL` | Replicate model name | `meta/meta-llama-3.1-70b-instruct` | No |
| `OPENROUTER_MODEL` | OpenRouter model name | `meta-llama/llama-3.1-70b-instruct` | No |
| `LLM_PROVIDER_PRIORITY` | Fallback order | `replicate,openrouter` | No |
| `LLM_TEMPERATURE` | LLM temperature | `0.2` | No |
| `LLM_TIMEOUT` | LLM timeout (seconds) | `60` | No |
| `EMBEDDING_MODEL` | Embedding model | `sentence-transformers/all-MiniLM-L6-v2` | No |
| `CHROMA_DB_PATH` | ChromaDB storage path | `./data/chromadb` | No |

### LLM Provider Options

**Replicate + OpenRouter (Recommended):**
```env
# Primary: Replicate (Free tier available)
REPLICATE_API_TOKEN=r8_...
REPLICATE_MODEL=meta/meta-llama-3.1-70b-instruct

# Backup: OpenRouter
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=meta-llama/llama-3.1-70b-instruct

# Fallback strategy
LLM_PROVIDER_PRIORITY=replicate,openrouter
```

**Alternative Models:**
```env
# Faster, cheaper (Replicate)
REPLICATE_MODEL=mistralai/mistral-7b-instruct-v0.2

# Premium backup (OpenRouter)
OPENROUTER_MODEL=anthropic/claude-3.5-haiku
```

**OpenRouter (Multiple Providers):**
```env
OPENROUTER_API_KEY=...
LLM_MODEL=openai/gpt-4
```

---

## Running the Application

### Development Mode

Open **3 terminal windows**:

**Terminal 1: API Server**
```bash
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2: Celery Worker**
```bash
source venv/bin/activate
celery -A app.workers.celery_app worker --loglevel=info
```

**Terminal 3: Celery Beat (Optional - for scheduled tasks)**
```bash
source venv/bin/activate
celery -A app.workers.celery_app beat --loglevel=info
```

### Production Mode (Docker)

```bash
docker-compose up -d
```

**Docker Compose includes:**
- API server (Uvicorn)
- Celery worker
- PostgreSQL
- Redis
- ChromaDB

---

## API Usage

### 1. Upload Documents

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "cv_file=@candidate_cv.pdf" \
  -F "project_file=@candidate_project.pdf"
```

**Response:**
```json
{
  "status": "success",
  "cv_document_id": "doc_cv_9a7f3e21b8c4d6f2",
  "project_document_id": "doc_proj_5c8e2d4f9b1a6e3c",
  "uploaded_at": "2025-01-21T14:30:00Z"
}
```

### 2. Trigger Evaluation

```bash
curl -X POST "http://localhost:8000/api/v1/evaluate" \
  -H "Content-Type: application/json" \
  -d '{
    "cv_document_id": "doc_cv_9a7f3e21b8c4d6f2",
    "project_document_id": "doc_proj_5c8e2d4f9b1a6e3c",
    "job_title": "Product Engineer (Backend)"
  }'
```

**Response:**
```json
{
  "status": "queued",
  "job_id": "eval_job_4d8f2e9c1b7a5f3e",
  "message": "Evaluation job queued successfully",
  "estimated_completion_time": "2-3 minutes",
  "poll_url": "/api/v1/result/eval_job_4d8f2e9c1b7a5f3e"
}
```

### 3. Poll for Results

```bash
# Poll every 10 seconds until completed
curl -X GET "http://localhost:8000/api/v1/result/eval_job_4d8f2e9c1b7a5f3e"
```

**Response (completed):**
```json
{
  "status": "completed",
  "job_id": "eval_job_4d8f2e9c1b7a5f3e",
  "completed_at": "2025-01-21T14:37:45Z",
  "duration_seconds": 90,
  "result": {
    "cv_evaluation": {
      "cv_match_rate": 0.82,
      "cv_feedback": "Strong technical background..."
    },
    "project_evaluation": {
      "project_score": 4.2,
      "project_feedback": "Solid implementation..."
    },
    "overall_summary": "Strong candidate with..."
  }
}
```

### 4. API Documentation

Interactive API docs available at:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Testing

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=app --cov-report=html
```

### Run Specific Test Categories

```bash
# Unit tests
pytest tests/unit/

# Integration tests
pytest tests/integration/

# API tests
pytest tests/api/
```

### Manual Testing

```bash
# Test upload endpoint
python scripts/test_upload.py

# Test full pipeline
python scripts/test_pipeline.py
```

---

## Project Structure

```
cv-screening/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── upload.py       # Document upload endpoint
│   │   │   ├── evaluate.py     # Evaluation trigger endpoint
│   │   │   ├── result.py       # Result retrieval endpoint
│   │   │   └── health.py       # Health check endpoint
│   │   └── dependencies.py     # Dependency injection
│   ├── core/
│   │   ├── config.py           # Configuration management
│   │   └── logging.py          # Logging setup
│   ├── db/
│   │   ├── models.py           # SQLAlchemy models
│   │   ├── database.py         # Database connection
│   │   └── repositories/       # Data access layer
│   ├── services/
│   │   ├── document_service.py # Document handling logic
│   │   ├── evaluation_service.py # Evaluation orchestration
│   │   └── rag_service.py      # RAG operations
│   ├── workers/
│   │   ├── celery_app.py       # Celery configuration
│   │   └── evaluation_worker.py # Evaluation pipeline worker
│   ├── llm/
│   │   ├── client.py           # LLM API client
│   │   ├── prompts.py          # Prompt templates
│   │   └── parser.py           # Response parsing
│   ├── rag/
│   │   ├── vector_store.py     # ChromaDB operations
│   │   ├── embeddings.py       # Embedding generation
│   │   └── retriever.py        # Context retrieval
│   ├── document/
│   │   ├── parser.py           # PDF parsing
│   │   └── preprocessor.py     # Text preprocessing
│   ├── schemas/
│   │   ├── document.py         # Document schemas
│   │   └── evaluation.py       # Evaluation schemas
│   └── main.py                 # FastAPI application
├── data/
│   ├── uploads/                # Uploaded documents
│   ├── reference_docs/         # Reference documents
│   ├── chromadb/               # Vector database
│   └── logs/                   # Application logs
├── docs/
│   ├── MANIFEST.md             # Project overview
│   ├── PROJECT_CONTEXT.md      # Business context
│   ├── MODULES.md              # Module descriptions
│   ├── API_CONTRACT.md         # API specifications
│   ├── LLM_PIPELINE.md         # LLM pipeline design
│   ├── COMPONENTS.md           # Component architecture
│   ├── WORKFLOWS.md            # Process flows
│   ├── EVALUATION_GUIDE.md     # Scoring rubric
│   └── PROMPTS_SPEC.md         # Prompt templates
├── scripts/
│   ├── init_db.py              # Database initialization
│   ├── ingest_reference_docs.py # RAG document ingestion
│   └── test_pipeline.py        # Pipeline testing
├── tests/
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   └── api/                    # API tests
├── .env.example                # Environment template
├── .gitignore
├── docker-compose.yml          # Docker orchestration
├── Dockerfile                  # Container image
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

---

## Documentation

Comprehensive documentation available in `docs/`:

- **[MANIFEST.md](docs/MANIFEST.md)** - Project scope and technology stack
- **[PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md)** - Business context and use cases
- **[MODULES.md](docs/MODULES.md)** - Technical module descriptions
- **[API_CONTRACT.md](docs/API_CONTRACT.md)** - API endpoint specifications
- **[LLM_PIPELINE.md](docs/LLM_PIPELINE.md)** - AI pipeline design
- **[COMPONENTS.md](docs/COMPONENTS.md)** - Internal component design
- **[WORKFLOWS.md](docs/WORKFLOWS.md)** - End-to-end process flows
- **[EVALUATION_GUIDE.md](docs/EVALUATION_GUIDE.md)** - Scoring rubric and logic
- **[PROMPTS_SPEC.md](docs/PROMPTS_SPEC.md)** - LLM prompt examples

---

## Development

### Code Style

```bash
# Format code
black app/ tests/

# Lint code
ruff check app/ tests/

# Type checking
mypy app/
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Adding New Features

1. Create feature branch: `git checkout -b feature/new-feature`
2. Implement feature with tests
3. Update documentation
4. Submit pull request

---

## Troubleshooting

### Common Issues

**Issue: "Connection refused" when starting API**
```bash
# Check if port 8000 is available
lsof -i :8000

# Kill process if needed
kill -9 <PID>
```

**Issue: Celery worker not processing jobs**
```bash
# Check Redis connection
redis-cli ping  # Should return "PONG"

# Check Celery worker status
celery -A app.workers.celery_app inspect active

# Restart worker
celery -A app.workers.celery_app worker --loglevel=debug
```

**Issue: "Database connection failed"**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Test connection
psql -h localhost -U cv_screening_user -d cv_screening

# Check DATABASE_URL in .env
```

**Issue: LLM API errors**
```bash
# Verify API key
echo $OPENAI_API_KEY

# Test API key
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# Check rate limits
# OpenAI free tier: 3 RPM, 40k TPM
```

**Issue: ChromaDB errors**
```bash
# Delete and recreate ChromaDB
rm -rf data/chromadb
python scripts/ingest_reference_docs.py
```

### Logs

```bash
# API logs
tail -f data/logs/app.log

# Celery logs
tail -f data/logs/celery.log

# PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql-15-main.log
```

---

## Contributing

Contributions welcome! Please follow these guidelines:

1. Fork the repository
2. Create feature branch
3. Write tests for new features
4. Ensure all tests pass
5. Update documentation
6. Submit pull request

### Development Setup

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Setup pre-commit hooks
pre-commit install
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- **FastAPI** - Modern Python web framework
- **LangChain** - LLM application framework
- **ChromaDB** - Open-source embedding database
- **OpenAI** - LLM API provider
- **Celery** - Distributed task queue

---

## Support

For issues, questions, or contributions:
- **GitHub Issues:** https://github.com/yourusername/cv-screening/issues
- **Email:** your.email@example.com
- **Documentation:** See `docs/` directory

---

**Built with ❤️ for automating technical hiring**
