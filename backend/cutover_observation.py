"""Local assessment of supplied post-cutover observations. No cloud writes."""

from typing import Any

from backend.history.model import record


def assess(
    previous_table: str,
    expected_table: str,
    observed_table: str | None,
    previous_table_available: bool | None,
    health_statuses: list[int],
    minimum_samples: int = 3,
) -> dict[str, Any]:
    if not previous_table or not expected_table or previous_table == expected_table:
        raise ValueError("Distinct previous and restored tables are required")
    if minimum_samples < 1:
        raise ValueError("At least one health sample is required")
    if observed_table != expected_table or previous_table_available is not True:
        outcome = "INCONCLUSIVE"
    elif any(status != 200 for status in health_statuses):
        outcome = "ROLLBACK_REVIEW_REQUIRED"
    elif len(health_statuses) < minimum_samples:
        outcome = "INCONCLUSIVE"
    else:
        outcome = "HEALTHY"
    return {
        "outcome": outcome,
        "sample_count": len(health_statuses),
        "previous_table_available": previous_table_available,
        "rollback_executed": False,
    }


def observation_record(
    event_id: str, timestamp: str, restored_table: str, assessment: dict[str, Any]
) -> dict[str, Any]:
    outcome = assessment["outcome"]
    statuses = {
        "HEALTHY": "SUCCEEDED",
        "ROLLBACK_REVIEW_REQUIRED": "FAILED",
        "INCONCLUSIVE": "PENDING",
    }
    if outcome not in statuses:
        raise ValueError("Unknown assessment outcome")
    return record(event_id, "CUTOVER", timestamp, restored_table, statuses[outcome])
