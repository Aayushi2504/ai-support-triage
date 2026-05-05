from models.schemas import ExtractedEntities
from services.ollama_client import ollama_client

SYSTEM = (
    "Extract entities from customer support messages. "
    "Use null for missing fields. Respond with JSON only."
)


async def extract_entities(message: str) -> tuple[ExtractedEntities, float]:
    prompt = f"""Extract entities from this message.

Fields:
- order_id: string or null
- product_name: string or null
- issue_type: string or null
- customer_sentiment: one of positive, neutral, negative, angry, or null
- urgency_level: one of low, medium, high, or null

Message:
{message}

Return JSON with those exact keys."""

    fallback = ExtractedEntities()
    result, latency_ms = await ollama_client.generate_validated(
        prompt, ExtractedEntities, system=SYSTEM, fallback=fallback
    )
    return result, latency_ms
