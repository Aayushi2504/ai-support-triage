from models.schemas import SummaryResult
from services.ollama_client import ollama_client

SYSTEM = "Summarize support tickets in 1-2 sentences for agent handoff. Respond with JSON only."


async def summarize_ticket(message: str, category: str, workflow: str) -> tuple[SummaryResult, float]:
    prompt = f"""Summarize this ticket in 1-2 sentences.

Message: {message}
Category: {category}
Workflow: {workflow}

Return JSON: {{"summary": "<1-2 sentence summary>"}}"""

    fallback = SummaryResult(
        summary=f"Customer inquiry regarding {category}; routed to {workflow}."
    )
    result, latency_ms = await ollama_client.generate_validated(
        prompt, SummaryResult, system=SYSTEM, fallback=fallback
    )
    return result, latency_ms
