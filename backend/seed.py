"""Seed database with synthetic resolved tickets and build FAISS index."""

import asyncio
import hashlib
import logging
from datetime import datetime, timedelta, timezone

from db import crud
from db.database import SessionLocal, init_db
from models.ticket import TicketStatus
from services.retrieval import retrieval_service

logger = logging.getLogger(__name__)

SYNTHETIC_TICKETS = [
    ("billing", "Customer reported duplicate charge on order #4521. Issued full refund within 24h.", "billing_team", "Refund processed for duplicate $45 charge."),
    ("billing", "Promo code SAVE20 failed at checkout. Applied retroactive 20% credit.", "billing_team", "Applied promotional credit to account."),
    ("billing", "Subscription cancelled but renewal charged. Reversed charge and confirmed cancellation.", "billing_team", "Subscription cancelled and charge reversed."),
    ("billing", "Invoice total mismatch resolved by sending corrected PDF receipt.", "billing_team", "Corrected invoice emailed to customer."),
    ("billing", "Payment failed but funds held. Released hold and retry succeeded.", "billing_team", "Payment issue resolved."),
    ("shipping", "Package stuck in transit 10 days. Escalated with carrier; delivered next day.", "logistics_team", "Carrier escalation resolved delivery."),
    ("shipping", "Wrong address delivery. Redirected package to correct address at no cost.", "logistics_team", "Package rerouted successfully."),
    ("shipping", "Marked delivered but not received. Replacement shipped with signature required.", "logistics_team", "Replacement order shipped."),
    ("shipping", "Express shipping downgraded. Refunded shipping difference.", "logistics_team", "Shipping fee refunded."),
    ("shipping", "Customs delay. Provided documentation; package cleared in 3 days.", "logistics_team", "Customs issue cleared."),
    ("product_defect", "Dead pixels on laptop screen. Full replacement under warranty.", "quality_team", "Replacement device shipped."),
    ("product_defect", "Headphones left channel dead. Sent new unit; prepaid return label provided.", "quality_team", "Replacement headphones sent."),
    ("product_defect", "Coffee maker leak. Refund issued; product recalled batch noted.", "quality_team", "Full refund processed."),
    ("product_defect", "Shoe sole separation. Exchange sent; quality ticket filed.", "quality_team", "Exchange processed."),
    ("product_defect", "Tablet won't charge. Cable replaced; issue was faulty accessory.", "quality_team", "New cable shipped."),
    ("account_issue", "Password reset emails not arriving. Whitelisted domain; reset succeeded.", "account_team", "Login restored."),
    ("account_issue", "2FA lockout. Identity verified; 2FA reset completed.", "account_team", "2FA reset completed."),
    ("account_issue", "Suspicious login flagged. Password reset forced; account secured.", "account_team", "Account secured."),
    ("account_issue", "Rewards points missing. Points credited manually.", "account_team", "Loyalty points restored."),
    ("account_issue", "Account suspension appeal approved. Access restored.", "account_team", "Account reinstated."),
    ("general_inquiry", "Customer asked about warranty length. Linked to warranty policy page.", "self_service", "Warranty FAQ shared."),
    ("general_inquiry", "Shipping to Canada inquiry. Provided international shipping rates.", "self_service", "International shipping info sent."),
    ("general_inquiry", "Student discount question. Shared verification process.", "self_service", "Student discount steps provided."),
    ("general_inquiry", "Return policy for opened items. Explained 30-day return window.", "self_service", "Return policy explained."),
    ("general_inquiry", "Mobile app availability confirmed for iOS and Android.", "self_service", "App store links shared."),
    ("escalation", "Angry customer threatened chargeback. Manager callback; 50% credit issued.", "escalation_queue", "Manager resolution with credit."),
    ("escalation", "Third failed delivery. Expedited replacement + shipping refund.", "escalation_queue", "VIP recovery package applied."),
    ("billing", "Tax calculation error fixed and difference refunded.", "billing_team", "Tax adjustment refunded."),
    ("shipping", "Missing items from box. Partial shipment resent.", "logistics_team", "Missing items shipped."),
    ("shipping", "Invalid tracking number regenerated.", "logistics_team", "New tracking provided."),
    ("product_defect", "Keyboard double-typing. Firmware update resolved issue.", "quality_team", "Firmware fix applied."),
    ("product_defect", "Jacket zipper broken. No-questions return accepted.", "quality_team", "Return label issued."),
    ("account_issue", "Email change not saving. Backend sync bug fixed for user.", "account_team", "Email updated."),
    ("account_issue", "Family plan invite expired. New invite sent.", "account_team", "New invite generated."),
    ("general_inquiry", "Bulk purchase inquiry referred to B2B sales.", "self_service", "B2B contact shared."),
    ("general_inquiry", "Gift card availability confirmed.", "self_service", "Gift card link sent."),
    ("billing", "Refund delay after return. Refund expedited.", "billing_team", "Refund expedited."),
    ("billing", "Card update assistance via secure portal.", "billing_team", "Payment method updated."),
    ("shipping", "Return pickup scheduled with carrier.", "logistics_team", "Pickup confirmed."),
    ("shipping", "Address change before ship. Updated in warehouse system.", "logistics_team", "Address updated."),
    ("product_defect", "Watch battery drain. Warranty replacement.", "quality_team", "Watch replaced."),
    ("product_defect", "Blade chipped on food processor. Part replaced.", "quality_team", "Replacement part sent."),
    ("account_issue", "Profile photo upload error. Cache cleared; upload works.", "account_team", "Profile updated."),
    ("account_issue", "Account merge completed for duplicate emails.", "account_team", "Accounts merged."),
    ("general_inquiry", "Service hours provided.", "self_service", "Hours shared."),
    ("general_inquiry", "User manual link for X200 model.", "self_service", "Manual link sent."),
    ("escalation", "Legal threat de-escalated by supervisor. Full order refund.", "escalation_queue", "Supervisor refund issued."),
    ("billing", "Receipt request fulfilled via email.", "billing_team", "Receipt sent."),
    ("shipping", "5-day ship delay. Apology credit applied.", "logistics_team", "Delay credit applied."),
    ("product_defect", "Phone case cracked. Replacement sent.", "quality_team", "Case replaced."),
    ("account_issue", "Data deletion request processed per GDPR.", "account_team", "Deletion completed."),
    ("general_inquiry", "Loyalty tier benefits explained.", "self_service", "Tier benefits documented."),
]


def _fallback_embedding(text: str, dim: int = 768) -> list[float]:
    """Deterministic pseudo-embedding when Ollama is unavailable."""
    digest = hashlib.sha256(text.encode()).digest()
    values = []
    for i in range(dim):
        byte = digest[i % len(digest)]
        values.append((byte / 255.0) * 2 - 1)
    return values


async def _embed_for_seed(text: str) -> list[float]:
    from services.ollama_client import ollama_client

    try:
        return await ollama_client.embed(text)
    except Exception as exc:
        logger.warning("Ollama embed failed, using fallback: %s", exc)
        return _fallback_embedding(text)


async def build_faiss_from_seed(tickets_meta: list[dict]) -> None:
    import faiss
    import numpy as np

    from config import get_settings

    settings = get_settings()
    embeddings = []
    for ticket in tickets_meta:
        text = f"{ticket['category']} {ticket['raw_message']} {ticket.get('summary', '')}"
        embeddings.append(await _embed_for_seed(text))

    matrix = np.array(embeddings, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    matrix = matrix / norms

    retrieval_service.index = faiss.IndexFlatIP(matrix.shape[1])
    retrieval_service.index.add(matrix)
    retrieval_service.metadata = tickets_meta
    retrieval_service.dimension = matrix.shape[1]
    retrieval_service._persist()


def _ticket_to_faiss_meta(ticket) -> dict:
    return {
        "id": ticket.id,
        "category": ticket.category or "",
        "raw_message": ticket.raw_message,
        "summary": ticket.summary or ticket.raw_message[:120],
        "suggested_reply": ticket.suggested_reply or "",
        "assigned_workflow": ticket.assigned_workflow or "",
    }


async def _ensure_faiss_index(db) -> None:
    retrieval_service.load_index()
    if retrieval_service.index is not None:
        return

    tickets = crud.get_all_tickets(db)
    if not tickets:
        logger.warning("No tickets in database — cannot build FAISS index")
        return

    faiss_meta = [_ticket_to_faiss_meta(t) for t in tickets]
    logger.info("Rebuilding FAISS index from %s existing tickets...", len(faiss_meta))
    await build_faiss_from_seed(faiss_meta)
    logger.info("FAISS index rebuilt (%s tickets indexed)", len(faiss_meta))


async def seed_database() -> None:
    init_db()
    db = SessionLocal()
    try:
        if crud.count_tickets(db) > 0:
            logger.info("Database already seeded (%s tickets)", crud.count_tickets(db))
            await _ensure_faiss_index(db)
            return

        logger.info("Seeding %s synthetic tickets...", len(SYNTHETIC_TICKETS))
        faiss_meta: list[dict] = []
        base_time = datetime.now(timezone.utc) - timedelta(days=30)

        for i, (category, message, workflow, reply) in enumerate(SYNTHETIC_TICKETS):
            created = base_time + timedelta(hours=i * 12)
            entities = {
                "order_id": f"ORD-{1000 + i}" if i % 3 == 0 else None,
                "product_name": "Various" if i % 2 == 0 else None,
                "issue_type": category,
                "customer_sentiment": "neutral",
                "urgency_level": "low" if category == "general_inquiry" else "medium",
            }
            ticket = crud.create_ticket(
                db,
                {
                    "raw_message": message,
                    "category": category,
                    "priority": "low" if category == "general_inquiry" else "medium",
                    "entities": entities,
                    "assigned_workflow": workflow,
                    "suggested_reply": reply,
                    "summary": message[:120],
                    "status": TicketStatus.RESOLVED.value,
                    "routing_confidence_score": 0.9,
                    "pipeline_latencies": {"seed": 0},
                    "similar_tickets": [],
                    "resolved_at": created + timedelta(hours=4),
                },
            )
            ticket.created_at = created  # type: ignore[misc]
            db.commit()

            faiss_meta.append(
                {
                    "id": ticket.id,
                    "category": category,
                    "raw_message": message,
                    "summary": message[:120],
                    "suggested_reply": reply,
                    "assigned_workflow": workflow,
                }
            )

        await build_faiss_from_seed(faiss_meta)
        logger.info("Seed complete: %s tickets, FAISS index built", len(faiss_meta))
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(seed_database())
