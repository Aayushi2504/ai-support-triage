from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from db.crud import get_prompt_experiments, get_routing_logs, get_tickets_for_analytics
from db.database import get_db
from models.schemas import AnalyticsSummary, ExperimentResult
from models.ticket import Ticket

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def analytics_summary(db: Session = Depends(get_db)):
    tickets = get_tickets_for_analytics(db)
    logs = get_routing_logs(db)

    counts_by_category: dict[str, int] = defaultdict(int)
    counts_by_status: dict[str, int] = defaultdict(int)
    sentiment_distribution: dict[str, int] = defaultdict(int)
    latency_sums: dict[str, list[float]] = defaultdict(list)
    volume_by_date: dict[str, int] = defaultdict(int)

    resolution_times: list[float] = []

    for ticket in tickets:
        if ticket.category:
            counts_by_category[ticket.category] += 1
        counts_by_status[ticket.status or "open"] += 1

        if ticket.entities and ticket.entities.get("customer_sentiment"):
            sentiment_distribution[ticket.entities["customer_sentiment"]] += 1
        else:
            sentiment_distribution["unknown"] += 1

        if ticket.pipeline_latencies:
            for stage, ms in ticket.pipeline_latencies.items():
                if stage.endswith("_llm"):
                    continue
                latency_sums[stage].append(float(ms))

        day = ticket.created_at.strftime("%Y-%m-%d") if ticket.created_at else "unknown"
        volume_by_date[day] += 1

        if ticket.resolved_at and ticket.created_at:
            delta = ticket.resolved_at - ticket.created_at
            resolution_times.append(delta.total_seconds() / 3600)

    avg_resolution = (
        sum(resolution_times) / len(resolution_times) if resolution_times else None
    )

    evaluated = [log for log in logs if log.is_correct is not None]
    correct = sum(1 for log in evaluated if log.is_correct)
    routing_accuracy = correct / len(evaluated) if evaluated else 1.0
    misrouting_rate = 1.0 - routing_accuracy

    avg_latency_by_stage = {
        stage: round(sum(values) / len(values), 2)
        for stage, values in latency_sums.items()
        if values
    }

    ticket_volume_over_time = [
        {"date": date, "count": count}
        for date, count in sorted(volume_by_date.items())
    ]

    routing_over_time = _routing_accuracy_over_time(logs)

    return AnalyticsSummary(
        counts_by_category=dict(counts_by_category),
        counts_by_status=dict(counts_by_status),
        avg_resolution_time_hours=round(avg_resolution, 2) if avg_resolution else None,
        routing_accuracy=round(routing_accuracy, 4),
        misrouting_rate=round(misrouting_rate, 4),
        avg_latency_by_stage=avg_latency_by_stage,
        sentiment_distribution=dict(sentiment_distribution),
        ticket_volume_over_time=ticket_volume_over_time,
        routing_accuracy_over_time=routing_over_time,
    )


def _routing_accuracy_over_time(logs) -> list[dict]:
    by_date: dict[str, list[bool]] = defaultdict(list)
    for log in logs:
        if log.is_correct is None:
            continue
        day = log.created_at.strftime("%Y-%m-%d") if log.created_at else "unknown"
        by_date[day].append(log.is_correct)

    return [
        {
            "date": date,
            "accuracy": round(sum(vals) / len(vals), 4),
            "total": len(vals),
        }
        for date, vals in sorted(by_date.items())
    ]


@router.get("/routing-over-time")
def routing_over_time(db: Session = Depends(get_db)):
    logs = get_routing_logs(db)
    return _routing_accuracy_over_time(logs)


@router.get("/experiments", response_model=list[ExperimentResult])
def prompt_experiments(db: Session = Depends(get_db)):
    return get_prompt_experiments(db)


@router.get("/experiments/summary")
def experiments_summary(db: Session = Depends(get_db)):
    experiments = get_prompt_experiments(db, limit=200)
    by_strategy: dict[str, dict] = defaultdict(
        lambda: {"accuracies": [], "latencies": [], "count": 0}
    )
    for exp in experiments:
        bucket = by_strategy[exp.strategy_name]
        bucket["count"] += 1
        if exp.accuracy is not None:
            bucket["accuracies"].append(exp.accuracy)
        if exp.latency_ms is not None:
            bucket["latencies"].append(exp.latency_ms)

    summary = []
    for name, data in by_strategy.items():
        accs = data["accuracies"]
        lats = data["latencies"]
        summary.append(
            {
                "strategy_name": name,
                "accuracy_pct": round(sum(accs) / len(accs) * 100, 2) if accs else None,
                "avg_latency_ms": round(sum(lats) / len(lats), 2) if lats else None,
                "sample_count": data["count"],
            }
        )
    return summary
