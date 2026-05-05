import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db.database import init_db
from routers import analytics, health, tickets
from seed import seed_database
from services.retrieval import retrieval_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting support triage API...")
    init_db()
    await seed_database()
    if retrieval_service.load_index():
        logger.info("FAISS index loaded into memory (%s tickets)", len(retrieval_service.metadata))
    else:
        logger.warning("FAISS index not loaded — run seed or check data/ paths")

    settings = get_settings()
    if settings.dev_mode:
        logger.info("DEV_MODE enabled — running benchmarks...")
        from evaluation.benchmarker import run_benchmarks
        await run_benchmarks()
        logger.info("Benchmarks complete.")

    yield
    logger.info("Shutting down support triage API...")


app = FastAPI(
    title="AI Support Triage API",
    description="AI-assisted customer support triage and response system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(tickets.router)
app.include_router(analytics.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
