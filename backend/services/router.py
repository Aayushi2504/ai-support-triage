from sqlalchemy.orm import Session

from db import crud
from models.schemas import ExtractedEntities, RoutingResult, TicketCategory, UrgencyLevel

WORKFLOW_ESCALATION = "escalation_queue"
WORKFLOW_BILLING = "billing_team"
WORKFLOW_SHIPPING = "logistics_team"
WORKFLOW_DEFECT = "quality_team"
WORKFLOW_ACCOUNT = "account_team"
WORKFLOW_SELF_SERVICE = "self_service"


def determine_workflow(
    category: TicketCategory,
    entities: ExtractedEntities,
) -> RoutingResult:
    sentiment = entities.customer_sentiment
    urgency = entities.urgency_level

    if sentiment and sentiment.value == "angry" and urgency == UrgencyLevel.HIGH:
        return RoutingResult(
            workflow=WORKFLOW_ESCALATION,
            confidence=0.95,
            reason="angry customer with high urgency",
        )

    if category == TicketCategory.ESCALATION:
        return RoutingResult(workflow=WORKFLOW_ESCALATION, confidence=0.9, reason="escalation category")

    mapping = {
        TicketCategory.BILLING: WORKFLOW_BILLING,
        TicketCategory.SHIPPING: WORKFLOW_SHIPPING,
        TicketCategory.PRODUCT_DEFECT: WORKFLOW_DEFECT,
        TicketCategory.ACCOUNT_ISSUE: WORKFLOW_ACCOUNT,
    }
    if category in mapping:
        return RoutingResult(workflow=mapping[category], confidence=0.85, reason=f"category={category.value}")

    if category == TicketCategory.GENERAL_INQUIRY and urgency == UrgencyLevel.LOW:
        return RoutingResult(
            workflow=WORKFLOW_SELF_SERVICE,
            confidence=0.8,
            reason="general inquiry with low urgency",
        )

    return RoutingResult(workflow=WORKFLOW_SELF_SERVICE, confidence=0.6, reason="default routing")


def route_and_log(
    db: Session,
    ticket_id: int | None,
    category: TicketCategory,
    entities: ExtractedEntities,
    correct_workflow: str | None = None,
) -> RoutingResult:
    result = determine_workflow(category, entities)
    crud.log_routing(
        db,
        ticket_id=ticket_id,
        predicted_workflow=result.workflow,
        correct_workflow=correct_workflow,
    )
    return result
