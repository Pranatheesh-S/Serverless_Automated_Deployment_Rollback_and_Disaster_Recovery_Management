from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from backend import recovery_steps as steps

REQUEST = "12345678-1234-1234-1234-123456789abc"
SOURCE = "arn:aws:dynamodb:ap-south-1:123456789012:table/tasks"
POINT = "arn:aws:backup:ap-southeast-1:123456789012:recovery-point:example"


def test_authorization_and_approval_are_closed() -> None:
    assert steps.authorization_pending({}, None) == {"authorized": False}
    assert steps.restore_name(REQUEST, SOURCE).startswith("dr-restore-")
    with pytest.raises(ValueError, match="differ"):
        steps.restore_name(
            REQUEST, "arn:aws:dynamodb:region:account:table/" + steps.restore_name(REQUEST, SOURCE)
        )


def test_duplicate_request_is_rejected() -> None:
    locks = Mock()
    locks.put_item.side_effect = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem"
    )
    locks.get_item.return_value = {"Item": {"owner": "other-execution"}}
    with patch("backend.recovery_steps.table", return_value=locks):
        with pytest.raises(ValueError, match="Duplicate"):
            steps.acquire({"request_id": REQUEST, "execution_id": "execution"}, None)


def test_restore_uses_new_table_and_idempotency_token() -> None:
    backup = Mock()
    backup.start_restore_job.return_value = {"RestoreJobId": REQUEST}
    dynamo = Mock()
    dynamo.describe_table.side_effect = ClientError(
        {"Error": {"Code": "ResourceNotFoundException"}}, "DescribeTable"
    )
    event = {"request_id": REQUEST, "recovery_point_arn": POINT}
    with (
        patch.dict("os.environ", {"EXPECTED_TABLE_ARN": SOURCE, "RESTORE_ROLE_ARN": "role"}),
        patch("backend.recovery_steps.inspect_point"),
        patch(
            "backend.recovery_steps.client",
            side_effect=lambda service: backup if service == "backup" else dynamo,
        ),
    ):
        result = steps.start_restore(event, None)
    assert result["restored_table"] != "tasks"
    args = backup.start_restore_job.call_args.kwargs
    assert args["Metadata"]["TargetTableName"] == result["restored_table"]
    assert len(args["IdempotencyToken"]) == 32


def test_existing_target_is_never_restored() -> None:
    backup = Mock()
    dynamo = Mock()
    with (
        patch.dict("os.environ", {"EXPECTED_TABLE_ARN": SOURCE}),
        patch("backend.recovery_steps.inspect_point"),
        patch(
            "backend.recovery_steps.client",
            side_effect=lambda service: backup if service == "backup" else dynamo,
        ),
    ):
        with pytest.raises(ValueError, match="already exists"):
            steps.start_restore({"request_id": REQUEST, "recovery_point_arn": POINT}, None)
    backup.start_restore_job.assert_not_called()


def test_recovery_point_must_match_source() -> None:
    backup = Mock()
    backup.describe_recovery_point.return_value = {
        "ResourceArn": "other",
        "Status": "COMPLETED",
        "RecoveryPointArn": POINT,
    }
    with (
        patch.dict("os.environ", {"EXPECTED_TABLE_ARN": SOURCE, "BACKUP_VAULT_NAME": "vault"}),
        patch("backend.recovery_steps.client", return_value=backup),
    ):
        with pytest.raises(ValueError, match="does not match"):
            steps.inspect_point({"recovery_point_arn": POINT}, None)


def test_report_never_claims_cutover() -> None:
    result = steps.report(
        {
            "restore_status": "COMPLETED",
            "table_ready": True,
            "request_id": REQUEST,
            "recovery_point_arn": POINT,
            "restore_job_id": REQUEST,
            "restored_table": "test",
        },
        None,
    )
    assert result["approval"] == "PENDING"
    assert result["cutover"] == "NOT_PERFORMED"


def test_workflow_transitions_are_closed_and_do_not_cut_over() -> None:
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    workflow = json.loads((root / "workflows/recovery.asl.json").read_text(encoding="utf-8"))
    states = workflow["States"]
    assert workflow["StartAt"] in states
    assert states["AuthorizationDecision"]["Default"] == "NotifyBlocked"
    assert states["AuthorizationRequired"]["Type"] == "Fail"
    assert states["ReviewRequired"]["Type"] == "Succeed"
    for state in states.values():
        targets = [state["Next"]] if "Next" in state else []
        targets.extend(c["Next"] for c in state.get("Choices", []))
        targets.extend(c["Next"] for c in state.get("Catch", []))
        if "Default" in state:
            targets.append(state["Default"])
        assert all(target in states for target in targets)
