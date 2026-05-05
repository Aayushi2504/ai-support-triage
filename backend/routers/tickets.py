from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from db.crud import get_ticket, list_tickets, update_ticket_status
from db.database import get_db
from models.schemas import (
    TicketBatchCreate,
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
)
from services.pipeline import process_ticket

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("/", response_model=TicketResponse)
async def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    result = await process_ticket(db, payload.raw_message)
    return result["ticket"]


@router.post("/batch", response_model=list[TicketResponse])
async def create_tickets_batch(payload: TicketBatchCreate, db: Session = Depends(get_db)):
    tickets = []
    for message in payload.messages:
        result = await process_ticket(db, message)
        tickets.append(result["ticket"])
    return tickets


@router.get("/", response_model=list[TicketResponse])
def get_tickets(
    status: str | None = Query(None),
    category: str | None = Query(None),
    priority: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return list_tickets(db, status=status, category=category, priority=priority, skip=skip, limit=limit)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket_detail(ticket_id: int, db: Session = Depends(get_db)):
    ticket = get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
def patch_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
):
    ticket = update_ticket_status(db, ticket_id, payload.status.value)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket
