import pytest

from backend.cutover_observation import assess, observation_record


def test_healthy_observations_do_not_execute_rollback() -> None:
    result = assess("old", "restored", "restored", True, [200, 200, 200])
    assert result["outcome"] == "HEALTHY"
    assert result["rollback_executed"] is False


def test_failed_health_requires_review() -> None:
    result = assess("old", "restored", "restored", True, [200, 503, 200])
    assert result["outcome"] == "ROLLBACK_REVIEW_REQUIRED"


def test_missing_evidence_is_inconclusive() -> None:
    assert assess("old", "restored", "restored", None, [200] * 3)["outcome"] == "INCONCLUSIVE"
    assert assess("old", "restored", "restored", True, [200])["outcome"] == "INCONCLUSIVE"
    with pytest.raises(ValueError, match="Distinct"):
        assess("same", "same", "same", True, [200] * 3)


def test_observation_history_has_no_raw_table_name() -> None:
    assessment = assess("old", "restored", "restored", True, [503])
    item = observation_record(
        "12345678-1234-1234-1234-123456789abc", "2026-01-01T00:00:00Z", "restored", assessment
    )
    assert item["event_type"] == "CUTOVER"
    assert item["status"] == "FAILED"
    assert "restored" not in str(item)
