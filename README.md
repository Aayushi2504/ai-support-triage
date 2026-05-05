# AI-Assisted Customer Support Triage & Response System

Full-stack AI-powered customer support triage: classify tickets, extract entities, route to workflows, generate grounded replies, and visualize analytics — all with **local LLM inference via Ollama**.

## Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy |
| Frontend | React 18, Tailwind CSS, Recharts |
| Database | PostgreSQL |
| Vector search | FAISS + Ollama embeddings |
| LLM | Ollama (`llama3.2` default) |

## Architecture

```
Customer Message
       │
       ▼
┌──────────────────┐     ┌─────────────┐
│  Classifier      │────▶│ Prompt A/B  │──▶ prompt_experiments
│  (zero/few-shot) │     └─────────────┘
└────────┬─────────┘
         ▼
┌──────────────────┐
│ Entity Extractor │
└────────┬─────────┘
         ▼
┌──────────────────┐     ┌─────────────┐
│ Router           │────▶│ routing_logs│
└────────┬─────────┘     └─────────────┘
         ▼
┌──────────────────┐     ┌─────────────┐
│ FAISS Retrieval  │◀────│ Seed tickets│
└────────┬─────────┘     └─────────────┘
         ▼
┌──────────────────┐
│ Reply Generator  │
│ + Summarizer     │
└────────┬─────────┘
         ▼
    PostgreSQL (tickets)
         │
         ▼
   React Dashboard
```

## Prerequisites

- Docker & Docker Compose
- [Ollama](https://ollama.com) installed **natively on your host** (for GPU + model storage)
- Node.js 18+ (for frontend dev)
- Python 3.11+ (optional, for local backend dev)

### Pull Ollama models

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

## Quick Start

### 1. Environment

```bash
cp .env.example .env
cp .env.example backend/.env
```

Edit `DATABASE_URL` if needed.

### 2. Start PostgreSQL + Backend

```bash
docker compose up -d db
# Wait for DB healthy, then:
docker compose up --build backend
```

> **Note:** Ollama runs on the host, not in Docker. The backend container reaches it via `host.docker.internal:11434`.

For **fully local dev** (no Docker for backend):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/tickets/` | Submit ticket, run full pipeline |
| POST | `/tickets/batch` | Bulk submit |
| GET | `/tickets/` | List tickets (filter by status, category) |
| GET | `/tickets/{id}` | Ticket detail |
| PATCH | `/tickets/{id}/status` | Update status |
| GET | `/analytics/summary` | Dashboard metrics |
| GET | `/analytics/experiments` | Prompt experiment runs |
| GET | `/analytics/experiments/summary` | Strategy comparison |

## Evaluation Pipeline

60 synthetic test cases cover angry customers, ambiguous messages, multi-issue tickets, and missing order info.

**Dev mode** (`DEV_MODE=true`): benchmark runs automatically on backend startup and writes results to `prompt_experiments`.

Run manually:

```bash
cd backend
python -c "
import asyncio
from db.database import SessionLocal, init_db
from evaluation.benchmarker import run_benchmark
init_db()
db = SessionLocal()
print(asyncio.run(run_benchmark(db)))
db.close()
"
```

View results at `/analytics/experiments` or the **Experiments** page in the UI.

## Seed Data

On first startup (empty DB), `seed.py` automatically:

1. Inserts 50 synthetic resolved tickets
2. Builds the FAISS index for retrieval
3. Persists index to `backend/data/`

Run manually: `python seed.py` from `backend/`.

## Project Structure

```
backend/
  main.py                 # FastAPI app + lifespan (seed, benchmark)
  routers/                # tickets, analytics
  services/               # classifier, entities, router, retrieval, reply
  models/                 # SQLAlchemy + Pydantic schemas
  db/                     # database + CRUD
  evaluation/             # benchmarker + 60 test cases
  seed.py
frontend/
  src/components/         # Dashboard, TicketSubmit, etc.
docker-compose.yml
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API |
| `OLLAMA_MODEL` | `llama3.2` | Generation model |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Embeddings |
| `DATABASE_URL` | PostgreSQL connection string |
| `DEV_MODE` | `false` | Auto-run benchmark on startup when `true` |

## License

MIT
