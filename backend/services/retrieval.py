import json
import logging
from pathlib import Path

import faiss
import numpy as np

from config import get_settings
from services.ollama_client import ollama_client

logger = logging.getLogger(__name__)
settings = get_settings()


class RetrievalService:
    def __init__(self) -> None:
        self.index: faiss.IndexFlatIP | None = None
        self.metadata: list[dict] = []
        self.dimension: int | None = None

    def _normalize(self, vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms

    async def embed_text(self, text: str) -> np.ndarray:
        embedding = await ollama_client.embed(text)
        vec = np.array(embedding, dtype=np.float32).reshape(1, -1)
        return self._normalize(vec)

    async def build_index(self, tickets: list[dict]) -> None:
        if not tickets:
            logger.warning("No tickets provided for FAISS index")
            return

        embeddings: list[list[float]] = []
        for ticket in tickets:
            text = f"{ticket.get('category', '')} {ticket.get('raw_message', '')} {ticket.get('summary', '')}"
            emb = await ollama_client.embed(text)
            embeddings.append(emb)

        matrix = np.array(embeddings, dtype=np.float32)
        matrix = self._normalize(matrix)
        self.dimension = matrix.shape[1]
        self.index = faiss.IndexFlatIP(self.dimension)
        self.index.add(matrix)
        self.metadata = tickets
        self._persist()

    def _persist(self) -> None:
        Path(settings.faiss_index_path).parent.mkdir(parents=True, exist_ok=True)
        if self.index is not None:
            faiss.write_index(self.index, settings.faiss_index_path)
        with open(settings.faiss_metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

    def load_index(self) -> bool:
        index_path = Path(settings.faiss_index_path)
        meta_path = Path(settings.faiss_metadata_path)
        if not index_path.exists() or not meta_path.exists():
            return False
        self.index = faiss.read_index(str(index_path))
        with open(meta_path, encoding="utf-8") as f:
            self.metadata = json.load(f)
        self.dimension = self.index.d
        return True

    async def retrieve_similar(self, message: str, top_k: int = 3) -> tuple[list[dict], float]:
        if self.index is None and not self.load_index():
            return [], 0.0

        query = await self.embed_text(message)
        scores, indices = self.index.search(query, min(top_k, len(self.metadata)))
        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0], strict=True):
            if idx < 0 or idx >= len(self.metadata):
                continue
            item = dict(self.metadata[idx])
            item["similarity_score"] = float(score)
            results.append(item)
        return results, 0.0


retrieval_service = RetrievalService()
