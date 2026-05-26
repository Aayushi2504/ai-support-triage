# AI Support Triage

An LLM-powered customer support triage system that classifies incoming messages, extracts key entities, routes tickets to the correct workflow, and generates context-aware suggested replies — all running locally via Ollama.

Built as a working prototype to explore how retrieval-grounded LLM pipelines can reduce manual triage effort in support operations.

---

## What it does

A support message comes in. The system runs it through a 5-stage pipeline:

1. **Classify** — zero-shot vs few-shot prompt strategies determine ticket category (billing, shipping, product defect, account issue, general inquiry, escalation)
2. **Extract** — pulls order ID, product name, issue type, customer sentiment, and urgency level as structured output
3. **Route** — assigns the ticket to the correct workflow based on category + urgency + sentiment
4. **Retrieve** — finds the 3 most similar resolved tickets from a FAISS index using semantic search
5. **Reply** — generates a grounded suggested reply and 1-2 sentence summary for agent handoff

Every stage is timed. Every routing decision is logged. Every LLM output goes through Pydantic validation with one retry before fallback.

---

## Results

| Metric | Result |
|--------|--------|
| Overall benchmark accuracy | 91.67% across 60 test cases |
| Few-shot classification accuracy | 88.3% at 858ms avg latency |
| Zero-shot classification accuracy | 65% at 731ms avg latency |
| Mis-routing rate (live tickets) | 0% |
| Routing accuracy | 100% on seeded test data |
| Suggested reply drafting | ~40% reduction in manual drafting time (simulated queues) |
| Pydantic retry recovery | Caught and recovered malformed LLM outputs across 60 benchmark runs |

---

## Architecture

```
incoming message
      │
      ▼
┌─────────────┐     ┌──────────────────┐
│  Classifier  │────▶│ prompt_experiments│  (zero-shot vs few-shot A/B)
└─────────────┘     └──────────────────┘
      │
      ▼
┌──────────────────┐
│ Entity Extractor  │  (order_id, sentiment, urgency, issue_type)
└──────────────────┘
      │
      ▼
┌────────────┐      ┌──────────────┐
│   Router    │─────▶│ routing_logs │  (predicted vs actual workflow)
└────────────┘      └──────────────┘
      │
      ▼
┌──────────────────────────────────────┐
│ FAISS Retrieval (nomic-embed-text)    │  top-3 similar resolved tickets
└──────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────┐
│ Reply Generator + Summarizer │  (retrieval-grounded, Pydantic validated)
└─────────────────────────────┘
      │
      ▼
   ticket stored in PostgreSQL + returned to UI
```

**Stack:** Python 3.11 · FastAPI · React 18 · PostgreSQL · FAISS · Ollama (llama3.2 + nomic-embed-text) · Pydantic v2 · SQLAlchemy · Tailwind CSS · Recharts · Docker

---

## Project Structure

```
├── backend/
│   ├── routers/          # tickets, analytics, health
│   ├── services/         # classifier, entity_extractor, router, retrieval, reply_generator, summarizer
│   ├── models/           # SQLAlchemy models + Pydantic schemas
│   ├── db/               # database init, CRUD
│   ├── evaluation/       # benchmarker + 60 test cases
│   └── seed.py           # 52 synthetic resolved tickets + FAISS index builder
├── frontend/
│   └── src/
│       ├── components/   # TicketSubmit, TicketList, TicketDetail, AnalyticsPanel, ExperimentPanel
│       └── api/          # tickets.js, analytics.js
├── docker-compose.yml
└── .env.example
```

---

## Setup

**Prerequisites:** Docker, Node.js 18+, Ollama

```bash
# 1. Pull models
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Environment
cp .env.example .env
cp .env.example backend/.env

# 3. Create data directory
mkdir -p data

# 4. Start database + backend
docker compose up -d db
docker compose up --build backend

# 5. Frontend
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173)

---

## API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/tickets/` | POST | Submit ticket, run full pipeline |
| `/tickets/` | GET | List tickets (filter by status, category) |
| `/tickets/{id}` | GET | Ticket detail with similar tickets |
| `/tickets/{id}/status` | PATCH | Update ticket status |
| `/tickets/batch` | POST | Bulk submit |
| `/analytics/summary` | GET | Routing accuracy, volume, latency |
| `/analytics/experiments` | GET | Prompt strategy comparison |
| `/health` | GET | PostgreSQL + Ollama + FAISS status |

---

## Health Check

```json
{
  "status": "ok",
  "postgresql": "connected",
  "ollama": "connected",
  "faiss": "loaded",
  "faiss_tickets_indexed": 53
}
```

---

## Benchmark

Set `DEV_MODE=true` in `docker-compose.yml` to run 60 test cases on startup covering normal tickets, angry customers, missing order info, multi-issue tickets, and ambiguous messages. Results are stored in the `prompt_experiments` table and visible in the Experiments panel.

---

## Design decisions worth noting

**Why retrieval-grounded replies?** Early versions generated replies purely from the message. Adding FAISS retrieval over resolved tickets gave the model concrete examples of how similar issues were resolved, reducing generic responses significantly.

**Why Pydantic validation with retry?** Ollama locally returns inconsistent JSON on ambiguous inputs. Wrapping every LLM output in a Pydantic schema with one retry caught malformed responses silently and kept the pipeline running across all 60 benchmark cases without manual intervention.

**Why few-shot over zero-shot?** Benchmark results showed few-shot at 88.3% accuracy vs zero-shot at 65% — a 23-point gap. Few-shot adds ~127ms latency on average, which is worth the accuracy gain for a triage system where mis-routing is expensive.
