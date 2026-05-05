from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class TicketCategory(str, Enum):
    BILLING = "billing"
    SHIPPING = "shipping"
    PRODUCT_DEFECT = "product_defect"
    ACCOUNT_ISSUE = "account_issue"
    GENERAL_INQUIRY = "general_inquiry"
    ESCALATION = "escalation"


class TicketStatusEnum(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    ANGRY = "angry"


class UrgencyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ClassificationResult(BaseModel):
    category: TicketCategory
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedEntities(BaseModel):
    order_id: str | None = None
    product_name: str | None = None
    issue_type: str | None = None
    customer_sentiment: Sentiment | None = None
    urgency_level: UrgencyLevel | None = None


class RoutingResult(BaseModel):
    workflow: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str | None = None


class ReplyResult(BaseModel):
    suggested_reply: str = Field(min_length=10)


class SummaryResult(BaseModel):
    summary: str = Field(min_length=5, max_length=500)


class TicketCreate(BaseModel):
    raw_message: str = Field(min_length=5)


class TicketBatchCreate(BaseModel):
    messages: list[str] = Field(min_length=1)


class TicketStatusUpdate(BaseModel):
    status: TicketStatusEnum

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.lower()
        return v


class TicketResponse(BaseModel):
    id: int
    raw_message: str
    category: str | None
    priority: str | None
    entities: dict | None
    assigned_workflow: str | None
    suggested_reply: str | None
    summary: str | None
    status: str
    routing_confidence_score: float | None
    pipeline_latencies: dict | None
    similar_tickets: list | None
    created_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


class AnalyticsSummary(BaseModel):
    counts_by_category: dict[str, int]
    counts_by_status: dict[str, int]
    avg_resolution_time_hours: float | None
    routing_accuracy: float
    misrouting_rate: float
    avg_latency_by_stage: dict[str, float]
    sentiment_distribution: dict[str, int]
    ticket_volume_over_time: list[dict[str, Any]]
    routing_accuracy_over_time: list[dict[str, Any]] = []


class ExperimentResult(BaseModel):
    id: int
    strategy_name: str
    accuracy: float | None
    latency_ms: float | None
    test_run_at: datetime
    details: dict | None = None

    model_config = {"from_attributes": True}
