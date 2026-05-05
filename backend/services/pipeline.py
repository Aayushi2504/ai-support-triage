import time
from typing import Any

from sqlalchemy.orm import Session

from db import crud
from models.schemas import TicketCategory
from services import classifier, entity_extractor, reply_generator, retrieval, router, summarizer


def _priority_from_entities(entities_dict: dict) -> str:
    urgency = entities_dict.get("urgency_level")
    if urgency == "high":
        return "high"
    if urgency == "medium":
        return "medium"
    return "low"


async def process_ticket(
    db: Session,
    raw_message: str,
    correct_workflow: str | None = None,
) -> dict[str, Any]:
    latencies: dict[str, float] = {}
    total_start = time.perf_counter()

    t0 = time.perf_counter()
    classification, classify_latency, strategy = await classifier.classify_with_ab_test(db, raw_message)
    latencies["classification"] = round((time.perf_counter() - t0) * 1000, 2)
    latencies["classification_llm"] = round(classify_latency, 2)

    t0 = time.perf_counter()
    entities, entity_latency = await entity_extractor.extract_entities(raw_message)
    latencies["entity_extraction"] = round((time.perf_counter() - t0) * 1000, 2)
    latencies["entity_extraction_llm"] = round(entity_latency, 2)

    entities_dict = entities.model_dump(mode="json")

    t0 = time.perf_counter()
    routing = router.determine_workflow(classification.category, entities)
    latencies["routing"] = round((time.perf_counter() - t0) * 1000, 2)

    t0 = time.perf_counter()
    similar, _ = await retrieval.retrieval_service.retrieve_similar(raw_message, top_k=3)
    latencies["retrieval"] = round((time.perf_counter() - t0) * 1000, 2)

    t0 = time.perf_counter()
    reply, reply_latency = await reply_generator.generate_reply(
        raw_message,
        classification.category.value,
        entities_dict,
        similar,
    )
    latencies["reply_generation"] = round((time.perf_counter() - t0) * 1000, 2)
    latencies["reply_generation_llm"] = round(reply_latency, 2)

    t0 = time.perf_counter()
    summary, summary_latency = await summarizer.summarize_ticket(
        raw_message,
        classification.category.value,
        routing.workflow,
    )
    latencies["summarization"] = round((time.perf_counter() - t0) * 1000, 2)
    latencies["summarization_llm"] = round(summary_latency, 2)

    latencies["total"] = round((time.perf_counter() - total_start) * 1000, 2)

    ticket_data = {
        "raw_message": raw_message,
        "category": classification.category.value,
        "priority": _priority_from_entities(entities_dict),
        "entities": entities_dict,
        "assigned_workflow": routing.workflow,
        "suggested_reply": reply.suggested_reply,
        "summary": summary.summary,
        "status": "open",
        "routing_confidence_score": routing.confidence,
        "pipeline_latencies": latencies,
        "similar_tickets": similar,
    }
    ticket = crud.create_ticket(db, ticket_data)

    crud.log_routing(
        db,
        ticket_id=ticket.id,
        predicted_workflow=routing.workflow,
        correct_workflow=correct_workflow,
    )

    result = {
        "ticket": ticket,
        "classification_strategy": strategy,
        "latencies": latencies,
    }
    return result
