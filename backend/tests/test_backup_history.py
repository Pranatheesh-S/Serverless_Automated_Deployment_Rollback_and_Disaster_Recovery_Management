import json
from unittest.mock import Mock, patch

import pytest

from backend.handlers.backup_history import lambda_handler
from backend.history.normalize import normalize

JOB = "12345678-1234-1234-1234-123456789abc"
RESOURCE = "arn:aws:dynamodb:ap-south-1:123456789012:table/tasks"
VAULT = "arn:aws:backup:ap-south-1:123456789012:backup-vault:tasks"
POINT = "arn:aws:backup:ap-south-1:123456789012:recovery-point:example"


def test_backup_job_metadata_and_duplicates() -> None:
    event = {
        "id": JOB,
        "time": "2026-01-01T02:01:00Z",
        "source": "aws.backup",
        "detail-type": "Backup Job State Change",
        "detail": {
            "backupJobId": JOB,
            "resourceArn": RESOURCE,
            "backupVaultArn": VAULT,
            "recoveryPointArn": POINT,
            "creationDate": "2026-01-01T02:00:00Z",
            "completionDate": "2026-01-01T02:01:00Z",
            "state": "COMPLETED",
            "statusMessage": "unbounded message",
        },
    }
    item = normalize(event)
    assert normalize(event) == item
    assert item["backup_job_id"] == JOB
    assert item["resource_arn"] == RESOURCE
    assert item["backup_vault_arn"] == VAULT
    assert item["recovery_point_arn"] == POINT
    assert item["backup_start_time"] == "2026-01-01T02:00:00Z"
    assert item["backup_completion_time"] == "2026-01-01T02:01:00Z"
    assert item["backup_status"] == "COMPLETED"
    assert "unbounded message" not in str(item)


def test_failed_job_omits_unavailable_fields() -> None:
    item = normalize(
        {
            "id": JOB,
            "time": "2026-01-01T02:00:00Z",
            "source": "aws.backup",
            "detail-type": "Backup Job State Change",
            "detail": {
                "backupJobId": JOB,
                "resourceArn": RESOURCE,
                "state": "FAILED",
                "statusMessage": "raw failure text",
            },
        }
    )
    assert item["error_code"] == "FAILED"
    assert "error_detail" in item
    assert "backup_completion_time" not in item
    assert "raw failure text" not in str(item)


def test_read_only_history_api() -> None:
    repo = Mock()
    repo.query.return_value = {"items": [], "next_cursor": "cursor"}
    with patch("backend.handlers.backup_history.repository", return_value=repo):
        response = lambda_handler(
            {
                "queryStringParameters": {"limit": "10", "status": "FAILED"},
                "pathParameters": {"job_id": JOB},
            },
            None,
        )
    assert response["statusCode"] == 200
    assert json.loads(response["body"])["data"]["next_cursor"] == "cursor"
    repo.query.assert_called_once_with(
        limit=10,
        cursor=None,
        event_type="BACKUP",
        status="FAILED",
        backup_job_id=JOB,
        backup_event_kind="BACKUP_JOB",
    )


@pytest.mark.parametrize(
    "params", [{"limit": "bad"}, {"status": "BAD"}, {"backup_job_id": "not-a-uuid"}]
)
def test_invalid_query(params: dict[str, str]) -> None:
    assert lambda_handler({"queryStringParameters": params}, None)["statusCode"] == 400
