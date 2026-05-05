import logging

from fastapi import APIRouter
from sqlalchemy import text

from db.database import engine
from services.ollama_client import ollama_client
from services.retrieval import retrieval_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


async def _check_postgresql() -> str:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "connected"
    except Exception as exc:
        logger.warning("PostgreSQL health check failed: %s", exc)
        return "unreachable"


async def _check_ollama() -> str:
    try:
        await ollama_client.embed("ping")
        return "connected"
    except Exception as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return "unreachable"


def _check_faiss() -> tuple[str, int]:
    try:
        retrieval_service.load_index()
    except Exception as exc:
        logger.warning("FAISS load_index failed: %s", exc)
        return "not loaded", 0

    if retrieval_service.index is not None:
        count = len(retrieval_service.metadata) or retrieval_service.index.ntotal
        return "loaded", int(count)

    return "not loaded", 0


@router.get("/health")
async def health():
    postgresql_status = await _check_postgresql()
    ollama_status = await _check_ollama()
    faiss_status, faiss_tickets_indexed = _check_faiss()

    all_ok = (
        postgresql_status == "connected"
        and ollama_status == "connected"
        and faiss_status == "loaded"
    )

    return {
        "status": "ok" if all_ok else "degraded",
        "postgresql": postgresql_status,
        "ollama": ollama_status,
        "faiss": faiss_status,
        "faiss_tickets_indexed": faiss_tickets_indexed,
    }
