from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from backend.backup_verification import evaluate
from backend.handlers.backup_verification import lambda_handler

NOW = datetime(2026, 1, 1, tzinfo=UTC)
RESOURCE = "arn:aws:dynamodb:ap-south-1:123456789012:table/tasks"
POINT = "arn:aws:backup:ap-south-1:123456789012:recovery-point:example"
JOB_ID = "12345678-1234-1234-1234-123456789abc"


def fixtures() -> tuple[dict[str, object], dict[str, object]]:
    job: dict[str, object] = {
        "State": "COMPLETED",
        "ResourceArn": RESOURCE,
        "RecoveryPointArn": POINT,
        "BackupVaultName": "tasks",
    }
    point: dict[str, object] = {
        "Status": "COMPLETED",
        "ResourceArn": RESOURCE,
        "RecoveryPointArn": POINT,
        "CalculatedLifecycle": {"DeleteAt": NOW + timedelta(days=30)},
    }
    return job, point


def test_operational_pass_is_not_a_restore_test() -> None:
    job, point = fixtures()
    report = evaluate(job, point, RESOURCE, 7, NOW)
    assert report["operational_status"] == "PASS"
    assert report["policy_status"] == "INCOMPLETE"
    assert report["encryption_policy"] == "NOT_EVALUATED"
    assert report["restore_tested"] is False


@pytest.mark.parametrize(
    ("field", "value", "check"),
    [
        ("ResourceArn", "another-resource", "resource_matches"),
        ("RecoveryPointArn", "another-point", "point_matches"),
        ("Status", "EXPIRED", "available_for_restore"),
        ("CalculatedLifecycle", {}, "retention_remaining"),
        ("CalculatedLifecycle", {"DeleteAt": NOW + timedelta(days=1)}, "retention_remaining"),
    ],
)
def test_invalid_recovery_point(field: str, value: object, check: str) -> None:
    job, point = fixtures()
    point[field] = value
    report = evaluate(job, point, RESOURCE, 7, NOW)
    assert report["operational_status"] == "FAIL"
    assert report["checks"][check] is False


def test_successful_job_alone_is_insufficient() -> None:
    job, _ = fixtures()
    assert evaluate(job, {}, RESOURCE, 7, NOW)["operational_status"] == "FAIL"


def test_lookup_failure_is_not_a_pass() -> None:
    client = Mock()
    client.describe_backup_job.side_effect = ClientError(
        {"Error": {"Code": "ResourceNotFoundException"}}, "DescribeBackupJob"
    )
    with (
        patch.dict("os.environ", {"EXPECTED_TABLE_ARN": RESOURCE}, clear=True),
        patch("backend.handlers.backup_verification.backup_client", return_value=client),
    ):
        report = lambda_handler({"backup_job_id": JOB_ID}, None)
    assert report["operational_status"] == "FAIL"
    assert report["reason"] == "BACKUP_LOOKUP_FAILED"
    client.describe_recovery_point.assert_not_called()


def test_handler_inspects_recovery_point() -> None:
    job, point = fixtures()
    client = Mock()
    client.describe_backup_job.return_value = job
    client.describe_recovery_point.return_value = point
    with (
        patch.dict("os.environ", {"EXPECTED_TABLE_ARN": RESOURCE}, clear=True),
        patch("backend.handlers.backup_verification.backup_client", return_value=client),
    ):
        report = lambda_handler({"backup_job_id": JOB_ID}, None)
    client.describe_recovery_point.assert_called_once_with(
        BackupVaultName="tasks", RecoveryPointArn=POINT
    )
    # The fixture's retention date is fixed, so only assert the lookup and policy fields.
    assert report["restore_tested"] is False


def test_kms_encryption_policy_evaluation() -> None:
    job, point = fixtures()
    kms_arn = "arn:aws:kms:ap-south-1:123456789012:key/test-key"
    point["EncryptionKeyArn"] = kms_arn
    passed = evaluate(job, point, RESOURCE, 7, NOW, expected_kms_key_arn=kms_arn)
    assert passed["encryption_policy"] == "PASS"
    assert passed["policy_status"] == "PASS"
    assert passed["checks"]["encryption_key_matches"] is True

    point["EncryptionKeyArn"] = "arn:aws:kms:ap-south-1:123456789012:key/other-key"
    failed = evaluate(job, point, RESOURCE, 7, NOW, expected_kms_key_arn=kms_arn)
    assert failed["encryption_policy"] == "FAIL"
    assert failed["policy_status"] == "FAIL"
    assert failed["checks"]["encryption_key_matches"] is False
