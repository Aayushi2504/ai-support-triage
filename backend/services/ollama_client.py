import json
import logging
import re
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
T = TypeVar("T", bound=BaseModel)


class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model
        self.embedding_model = settings.ollama_embedding_model

    async def generate(self, prompt: str, system: str | None = None) -> tuple[str, float]:
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()

        latency_ms = float(data.get("total_duration", 0)) / 1_000_000
        return data.get("response", ""), latency_ms

    async def embed(self, text: str) -> list[float]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.embedding_model, "prompt": text},
            )
            response.raise_for_status()
            data = response.json()
        return data["embedding"]

    @staticmethod
    def parse_json_response(raw: str) -> dict[str, Any]:
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise

    async def generate_validated(
        self,
        prompt: str,
        model_cls: type[T],
        system: str | None = None,
        fallback: T | None = None,
    ) -> tuple[T, float]:
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                raw, latency_ms = await self.generate(prompt, system=system)
                parsed = self.parse_json_response(raw)
                return model_cls.model_validate(parsed), latency_ms
            except (ValidationError, json.JSONDecodeError, KeyError) as exc:
                last_error = exc
                logger.warning("Ollama validation failed (attempt %s): %s", attempt + 1, exc)
        if fallback is not None:
            return fallback, 0.0
        raise ValueError(f"Failed to parse LLM output: {last_error}")


ollama_client = OllamaClient()
