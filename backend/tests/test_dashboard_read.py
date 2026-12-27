import json
from decimal import Decimal
from typing import Any
from unittest.mock import Mock, patch

from backend.handlers.dashboard_read import lambda_handler
from backend.recovery_steps import record_history

ID = "12345678-1234-1234-1234-123456789abc"


def call(route: str, params: dict[str, str] | None = None, method: str = "GET") -> dict[str, Any]:
    return lambda_handler(
        {"httpMethod": method, "resource": route, "queryStringParameters": params}, None
    )


def test_history_responses_exclude_infrastructure_fields() -> None:
    repo = Mock()
    repo.query.return_value = {
        "items": [
            {
                "event_id": ID,
                "event_type": "BACKUP",
                "status": "FAILED",
                "resource_arn": "internal",
                "resource_id": "internal",
            }
        ],
        "next_cursor": "next",
    }
    with patch("backend.handlers.dashboard_read.repository", return_value=repo):
        result = call("/dashboard/backups", {"limit": "10", "status": "FAILED"})
    body = json.loads(result["body"])
    assert result["statusCode"] == 200
    assert "internal" not in str(body)
    assert body["data"]["next_cursor"] == "next"
    repo.query.assert_called_once_with(limit=10, cursor=None, event_type="BACKUP", status="FAILED")


def test_reports_use_separate_stream_and_convert_decimal() -> None:
    repo = Mock()
    repo.query.return_value = {
        "items": [{"report_id": ID, "sample_count": Decimal(3), "restored_table": "internal"}],
        "next_cursor": None,
    }
    with patch("backend.handlers.dashboard_read.repository", return_value=repo):
        result = call("/dashboard/reports")
    assert json.loads(result["body"])["data"]["items"] == [{"report_id": ID, "sample_count": 3}]
    repo.query.assert_called_once_with(limit=50, cursor=None, stream="REPORTS")


def test_invalid_requests_do_not_query_storage() -> None:
    with patch("backend.handlers.dashboard_read.repository") as repo:
        assert call("/dashboard/audit", {"limit": "101"})["statusCode"] == 400
        assert call("/dashboard/audit", {"status": "BAD"})["statusCode"] == 400
        assert call("/dashboard/audit", {"table": "other"})["statusCode"] == 400
        assert call("/dashboard/audit", method="POST")["statusCode"] == 405
        assert call("/dashboard/approve")["statusCode"] == 404
    repo.assert_not_called()


def test_health_reports_only_table_state() -> None:
    client = Mock()
    client.describe_table.return_value = {
        "Table": {"TableStatus": "ACTIVE", "TableArn": "internal"}
    }
    with (
        patch.dict("os.environ", {"TASK_TABLE_NAME": "tasks"}),
        patch("backend.handlers.dashboard_read.dynamodb_client", return_value=client),
    ):
        result = call("/dashboard/health")
    assert result["statusCode"] == 200
    assert "internal" not in result["body"]


def test_validation_report_is_persisted_without_table_name() -> None:
    repo = Mock()
    with (
        patch("backend.recovery_steps.table"),
        patch("backend.recovery_steps.HistoryRepository", return_value=repo),
    ):
        record_history(
            {
                "execution_id": "execution",
                "timestamp": "2026-01-01T00:00:00Z",
                "restored_table": "internal",
                "restore_job_id": ID,
                "report": {"request_id": ID, "sample_count": 2},
            },
            None,
        )
    report = repo.put.call_args.args[0]
    assert report["stream"] == "REPORTS"
    assert report["sample_count"] == 2
    assert "internal" not in str(report)
