from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from backend.history.model import identifier, record
from backend.history.normalize import normalize, normalize_rollback_sns
from backend.history.repository import HistoryRepository, decode_cursor, encode_cursor

EVENT_ID = "12345678-1234-1234-1234-123456789abc"
TIME = "2026-01-01T00:00:00Z"


def test_deployment_record_minimizes_payload() -> None:
    event = {
        "id": EVENT_ID,
        "time": TIME,
        "source": "aws.codedeploy",
        "detail-type": "CodeDeploy Deployment State-change Notification",
        "detail": {
            "state": "FAILURE",
            "deploymentGroup": "tasks-dev",
            "deploymentId": "d-75I7MBT7C",
            "message": "sensitive free text",
        },
    }
    item = normalize(event)
    assert item["event_type"] == "DEPLOYMENT"
    assert item["status"] == "FAILED"
    assert item["deployment_id"] == "d-75I7MBT7C"
    assert item["resource_id"] == identifier("tasks-dev")
    assert "sensitive free text" not in str(item)
    assert item["error_code"] == "FAILED"


def test_backup_and_recovery_records() -> None:
    backup = normalize(
        {
            "id": EVENT_ID,
            "time": TIME,
            "source": "aws.backup",
            "detail-type": "Backup Job State Change",
            "detail": {"state": "COMPLETED", "resourceArn": "table-arn", "backupJobId": EVENT_ID},
        }
    )
    assert backup["event_type"] == "BACKUP"
    assert backup["backup_job_id"] == EVENT_ID
    recovery = normalize(
        {
            "id": EVENT_ID,
            "time": TIME,
            "source": "aws.states",
            "detail-type": "Step Functions Execution Status Change",
            "detail": {
                "status": "TIMED_OUT",
                "stateMachineArn": "machine-arn",
                "executionId": "arn:aws:states:ap-south-1:123456789012:execution:machine:run",
            },
        }
    )
    assert recovery["event_type"] == "RECOVERY"
    assert len(recovery["recovery_job_id"]) == 64


def test_rollback_notification() -> None:
    item = normalize_rollback_sns(
        {
            "eventTriggerName": "TaskRollbackEvent",
            "deploymentId": "d-75I7MBT7C",
            "deploymentGroupName": "tasks-dev",
            "errorInformation": {"ErrorMessage": "omit"},
        },
        EVENT_ID,
        TIME,
    )
    assert item["event_type"] == "ROLLBACK"
    assert "omit" not in str(item)
    with pytest.raises(ValueError, match="rollback"):
        normalize_rollback_sns({}, EVENT_ID, TIME)


def test_invalid_timestamp_and_identifier() -> None:
    with pytest.raises(ValueError):
        record(EVENT_ID, "BACKUP", "2026-01-01T00:00:00", "resource", "FAILED")
    with pytest.raises(ValueError):
        record(EVENT_ID, "BACKUP", TIME, "", "FAILED")


def test_query_pagination_and_filters() -> None:
    table = Mock()
    key = {"stream": "OPERATIONS", "event_key": "2026-01-01T00:00:00Z#id"}
    table.query.return_value = {
        "Items": [
            {"stream": "OPERATIONS", "event_key": "key", "expires_at": 100, "status": "FAILED"}
        ],
        "LastEvaluatedKey": key,
    }
    result = HistoryRepository(table).query(limit=10, status="FAILED", event_type="BACKUP")
    assert result["items"] == [{"status": "FAILED"}]
    assert decode_cursor(result["next_cursor"]) == key
    assert "FilterExpression" in table.query.call_args.kwargs
    HistoryRepository(table).query(cursor=encode_cursor(key))
    assert table.query.call_args.kwargs["ExclusiveStartKey"] == key
    with pytest.raises(ValueError):
        HistoryRepository(table).query(limit=101)
    with pytest.raises(ValueError):
        decode_cursor("invalid")


def test_duplicate_write_is_idempotent() -> None:
    table = Mock()
    table.put_item.side_effect = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem"
    )
    HistoryRepository(table).put({"event_key": "key"})
    table.put_item.assert_called_once()


def test_ingest_rollback_ignores_other_groups() -> None:
    import json
    from unittest.mock import patch

    from backend.handlers.history import ingest

    repo = Mock()
    message = {
        "eventTriggerName": "TaskRollbackEvent",
        "deploymentGroupName": "tasks-dev",
        "deploymentId": "d-75I7MBT7C",
    }
    event = {
        "Records": [
            {"Sns": {"Message": json.dumps(message), "MessageId": EVENT_ID, "Timestamp": TIME}}
        ]
    }
    with (
        patch.dict("os.environ", {"DEPLOYMENT_GROUP": "tasks-dev"}, clear=True),
        patch("backend.handlers.history.repository", return_value=repo),
    ):
        assert ingest(event, None) == {"recorded": 1}
        message["deploymentGroupName"] = "other"
        event["Records"][0]["Sns"]["Message"] = json.dumps(message)
        assert ingest(event, None) == {"recorded": 0}
    repo.put.assert_called_once()
