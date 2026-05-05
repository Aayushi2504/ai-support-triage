from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.schemas import TicketStatusEnum
from models.ticket import PromptExperiment, RoutingLog, Ticket


def count_tickets(db: Session) -> int:
    return db.query(func.count(Ticket.id)).scalar() or 0


def create_ticket(db: Session, data: dict) -> Ticket:
    ticket = Ticket(**data)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def get_ticket(db: Session, ticket_id: int) -> Ticket | None:
    return db.query(Ticket).filter(Ticket.id == ticket_id).first()


def list_tickets(
    db: Session,
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Ticket]:
    query = db.query(Ticket).order_by(Ticket.created_at.desc())
    if status:
        query = query.filter(Ticket.status == status)
    if category:
        query = query.filter(Ticket.category == category)
    if priority:
        query = query.filter(Ticket.priority == priority)
    return query.offset(skip).limit(limit).all()


def update_ticket_status(db: Session, ticket_id: int, status: str) -> Ticket | None:
    ticket = get_ticket(db, ticket_id)
    if not ticket:
        return None
    ticket.status = status
    if status == TicketStatusEnum.RESOLVED.value:
        ticket.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    return ticket


def log_routing(
    db: Session,
    ticket_id: int | None,
    predicted_workflow: str,
    correct_workflow: str | None = None,
) -> RoutingLog:
    is_correct = None
    if correct_workflow is not None:
        is_correct = predicted_workflow == correct_workflow
    log = RoutingLog(
        ticket_id=ticket_id,
        predicted_workflow=predicted_workflow,
        correct_workflow=correct_workflow,
        is_correct=is_correct,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def save_prompt_experiment(
    db: Session,
    strategy_name: str,
    accuracy: float | None,
    latency_ms: float | None,
    details: dict | None = None,
) -> PromptExperiment:
    experiment = PromptExperiment(
        strategy_name=strategy_name,
        accuracy=accuracy,
        latency_ms=latency_ms,
        details=details,
    )
    db.add(experiment)
    db.commit()
    db.refresh(experiment)
    return experiment


def get_prompt_experiments(db: Session, limit: int = 50) -> list[PromptExperiment]:
    return (
        db.query(PromptExperiment)
        .order_by(PromptExperiment.test_run_at.desc())
        .limit(limit)
        .all()
    )


def get_routing_logs(db: Session) -> list[RoutingLog]:
    return db.query(RoutingLog).order_by(RoutingLog.created_at.desc()).all()


def get_all_tickets(db: Session) -> list[Ticket]:
    return db.query(Ticket).all()


def get_tickets_for_analytics(db: Session) -> list[Ticket]:
    return db.query(Ticket).order_by(Ticket.created_at.asc()).all()
