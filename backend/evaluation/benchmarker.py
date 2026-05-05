import logging
import time
from typing import Any

from sqlalchemy.orm import Session

from db import crud
from evaluation.test_cases import TEST_CASES, EvalCase
from services import classifier, entity_extractor, router
from services.router import determine_workflow

logger = logging.getLogger(__name__)


async def run_benchmark(db: Session) -> dict[str, Any]:
    """Run evaluation suite without full pipeline (faster, no DB tickets)."""
    results: list[dict[str, Any]] = []
    category_correct = 0
    routing_correct = 0
    total_latency = 0.0
    count = 0

    strategy_latencies: dict[str, list[float]] = {"zero_shot": [], "few_shot": []}
    strategy_correct: dict[str, int] = {"zero_shot": 0, "few_shot": 0}
    strategy_total: dict[str, int] = {"zero_shot": 0, "few_shot": 0}

    for case in TEST_CASES:
        case_result = await _evaluate_case(db, case)
        results.append(case_result)
        if case_result["category_pass"]:
            category_correct += 1
        if case_result["routing_pass"]:
            routing_correct += 1
        total_latency += case_result["latency_ms"]
        count += 1

        for strategy in ("zero_shot", "few_shot"):
            strat = case_result["strategies"].get(strategy, {})
            strategy_total[strategy] += 1
            strategy_latencies[strategy].append(strat.get("latency_ms", 0))
            if strat.get("category_pass"):
                strategy_correct[strategy] += 1

    overall_accuracy = category_correct / count if count else 0
    routing_accuracy = routing_correct / count if count else 0
    avg_latency = total_latency / count if count else 0

    for strategy in ("zero_shot", "few_shot"):
        acc = strategy_correct[strategy] / strategy_total[strategy] if strategy_total[strategy] else 0
        lat = (
            sum(strategy_latencies[strategy]) / len(strategy_latencies[strategy])
            if strategy_latencies[strategy]
            else 0
        )
        crud.save_prompt_experiment(
            db,
            strategy_name=f"benchmark_{strategy}",
            accuracy=round(acc, 4),
            latency_ms=round(lat, 2),
            details={
                "correct": strategy_correct[strategy],
                "total": strategy_total[strategy],
                "eval_type": "startup_benchmark",
            },
        )

    crud.save_prompt_experiment(
        db,
        strategy_name="benchmark_overall",
        accuracy=round(overall_accuracy, 4),
        latency_ms=round(avg_latency, 2),
        details={
            "routing_accuracy": round(routing_accuracy, 4),
            "passed": category_correct,
            "failed": count - category_correct,
            "total_cases": count,
        },
    )

    return {
        "overall_accuracy": round(overall_accuracy, 4),
        "routing_accuracy": round(routing_accuracy, 4),
        "avg_latency_ms": round(avg_latency, 2),
        "total_cases": count,
        "results": results,
    }


async def _evaluate_case(db: Session, case: EvalCase) -> dict[str, Any]:
    start = time.perf_counter()
    strategies: dict[str, Any] = {}
    category_pass = False
    routing_pass = False

    entities, _ = await entity_extractor.extract_entities(case.message)

    for strategy in ("zero_shot", "few_shot"):
        classification, latency = await classifier.classify(case.message, strategy)
        predicted_cat = classification.category.value
        routing = determine_workflow(classification.category, entities)
        cat_ok = predicted_cat == case.expected_category
        route_ok = routing.workflow == case.expected_workflow
        strategies[strategy] = {
            "predicted_category": predicted_cat,
            "predicted_workflow": routing.workflow,
            "category_pass": cat_ok,
            "routing_pass": route_ok,
            "latency_ms": latency,
            "confidence": classification.confidence,
        }

    best = max(strategies.values(), key=lambda s: s["confidence"])
    category_pass = best["category_pass"]
    routing_pass = best["routing_pass"]

    crud.log_routing(
        db,
        ticket_id=None,
        predicted_workflow=best["predicted_workflow"],
        correct_workflow=case.expected_workflow,
    )

    return {
        "case_id": case.id,
        "description": case.description,
        "category_pass": category_pass,
        "routing_pass": routing_pass,
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "strategies": strategies,
    }


async def run_benchmarks() -> dict[str, Any]:
    """Run the evaluation suite (creates its own DB session)."""
    from db.database import SessionLocal

    db = SessionLocal()
    try:
        return await run_benchmark(db)
    finally:
        db.close()
