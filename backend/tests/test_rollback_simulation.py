from unittest.mock import patch

import pytest

from scripts.rollback_history import apply_event
from simulation.handler import lambda_handler


def test_simulation_disabled_by_default() -> None:
    with patch.dict("os.environ", {}, clear=True):
        assert lambda_handler({}, None)["statusCode"] == 200


def test_simulation_requires_test_environment() -> None:
    with patch.dict(
        "os.environ",
        {"ENVIRONMENT": "production", "FAILURE_SIMULATION_ENABLED": "true"},
        clear=True,
    ):
        assert lambda_handler({}, None)["statusCode"] == 200


def test_enabled_simulation_returns_unhealthy() -> None:
    with patch.dict(
        "os.environ",
        {"ENVIRONMENT": "rollback-test", "FAILURE_SIMULATION_ENABLED": "true"},
        clear=True,
    ):
        assert lambda_handler({}, None)["statusCode"] == 503


def test_rollback_history_and_duplicate() -> None:
    history: list[dict[str, str]] = []
    for state in ("STARTED", "ALARM_STOPPED", "ROLLBACK_STARTED", "ROLLED_BACK"):
        event = {
            "deployment_id": "test-1",
            "state": state,
            "timestamp": "2026-01-01T00:00:00Z",
            "version": "2",
        }
        history = apply_event(history, event)
    assert len(history) == 4
    assert apply_event(history, event) == history
    with pytest.raises(ValueError, match="transition"):
        apply_event(history, {**event, "state": "SUCCEEDED"})


def test_history_rejects_incomplete_metadata() -> None:
    with pytest.raises(ValueError, match="required"):
        apply_event([], {"state": "STARTED"})


def test_render_failure_changes_version_and_enables_test_condition() -> None:
    from pathlib import Path

    from scripts.render_rollback_test import render_failure

    baseline = (Path(__file__).resolve().parents[2] / "template-rollback-test.yaml").read_text(
        encoding="utf-8"
    )
    failure = render_failure(baseline)
    assert "!Equals [baseline, failure]" in baseline
    assert "!Equals [failure, failure]" in failure
    assert "AutoPublishCodeSha256:" in failure
    assert failure != baseline
    assert "AWS::Serverless::Api" not in failure


def test_render_rejects_unexpected_template() -> None:
    from scripts.render_rollback_test import render_failure

    with pytest.raises(ValueError, match="markers"):
        render_failure("unexpected")


def test_failure_emits_stack_scoped_metric(capsys: pytest.CaptureFixture[str]) -> None:
    import json

    with patch.dict(
        "os.environ",
        {
            "ENVIRONMENT": "rollback-test",
            "FAILURE_SIMULATION_ENABLED": "true",
            "TEST_STACK": "test",
        },
        clear=True,
    ):
        lambda_handler({}, None)
    metric = json.loads(capsys.readouterr().out)
    assert metric["StackName"] == "test"
    assert metric["UnhealthyResponse"] == 1
    assert metric["_aws"]["CloudWatchMetrics"][0]["Namespace"] == "RollbackSimulation"
