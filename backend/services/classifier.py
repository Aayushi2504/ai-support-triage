from sqlalchemy.orm import Session

from db import crud
from models.schemas import ClassificationResult, TicketCategory
from services.ollama_client import ollama_client

CATEGORIES = [c.value for c in TicketCategory]

ZERO_SHOT_SYSTEM = (
    "You are a customer support ticket classifier. "
    "Respond with JSON only: {\"category\": \"<one of categories>\", \"confidence\": 0.0-1.0}"
)

FEW_SHOT_SYSTEM = ZERO_SHOT_SYSTEM + (
    "\n\nExamples:\n"
    '- "I was charged twice" -> billing, 0.95\n'
    '- "Package never arrived" -> shipping, 0.92\n'
    '- "Screen cracked on arrival" -> product_defect, 0.9\n'
    '- "Cannot reset password" -> account_issue, 0.88\n'
    '- "What are your hours?" -> general_inquiry, 0.85\n'
    '- "This is unacceptable, cancel everything NOW" -> escalation, 0.93'
)


def _build_prompt(message: str, strategy: str) -> str:
    cats = ", ".join(CATEGORIES)
    return (
        f"Classify this support message into exactly one category.\n"
        f"Valid categories: {cats}\n\n"
        f"Message:\n{message}\n\n"
        f"Strategy: {strategy}\n"
        f'Return JSON: {{"category": "<category>", "confidence": <float>}}'
    )


async def classify(message: str, strategy: str = "zero_shot") -> tuple[ClassificationResult, float]:
    system = FEW_SHOT_SYSTEM if strategy == "few_shot" else ZERO_SHOT_SYSTEM
    fallback = ClassificationResult(category=TicketCategory.GENERAL_INQUIRY, confidence=0.5)
    prompt = _build_prompt(message, strategy)
    result, latency_ms = await ollama_client.generate_validated(
        prompt, ClassificationResult, system=system, fallback=fallback
    )
    return result, latency_ms


async def classify_with_ab_test(db: Session, message: str) -> tuple[ClassificationResult, float, str]:
    """Run zero-shot; periodically log few-shot experiment metrics."""
    zero_result, zero_latency = await classify(message, "zero_shot")
    few_result, few_latency = await classify(message, "few_shot")

    chosen = zero_result
    strategy = "zero_shot"
    if few_result.confidence > zero_result.confidence:
        chosen = few_result
        strategy = "few_shot"

    crud.save_prompt_experiment(
        db,
        strategy_name="zero_shot",
        accuracy=zero_result.confidence,
        latency_ms=zero_latency,
        details={"category": zero_result.category.value},
    )
    crud.save_prompt_experiment(
        db,
        strategy_name="few_shot",
        accuracy=few_result.confidence,
        latency_ms=few_latency,
        details={"category": few_result.category.value},
    )
    return chosen, zero_latency + few_latency, strategy
