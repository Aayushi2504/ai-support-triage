from models.schemas import ReplyResult
from services.ollama_client import ollama_client

SYSTEM = (
    "You are a helpful customer support agent. "
    "Generate professional, empathetic replies grounded in similar past resolutions. "
    "Respond with JSON only."
)


async def generate_reply(
    message: str,
    category: str,
    entities: dict,
    similar_tickets: list[dict],
) -> tuple[ReplyResult, float]:
    context_parts = []
    for i, ticket in enumerate(similar_tickets[:3], 1):
        context_parts.append(
            f"Similar #{i} (score={ticket.get('similarity_score', 0):.2f}):\n"
            f"  Message: {ticket.get('raw_message', '')[:200]}\n"
            f"  Resolution: {ticket.get('suggested_reply', ticket.get('summary', 'N/A'))[:300]}"
        )
    context = "\n".join(context_parts) if context_parts else "No similar tickets found."

    prompt = f"""Write a suggested reply for this support ticket.

Current message:
{message}

Category: {category}
Entities: {entities}

Similar resolved tickets:
{context}

Return JSON: {{"suggested_reply": "<your reply, 2-4 sentences>"}}"""

    fallback = ReplyResult(
        suggested_reply=(
            "Thank you for reaching out. We understand your concern and are looking into it. "
            "A support specialist will follow up shortly with an update."
        )
    )
    result, latency_ms = await ollama_client.generate_validated(
        prompt, ReplyResult, system=SYSTEM, fallback=fallback
    )
    return result, latency_ms
