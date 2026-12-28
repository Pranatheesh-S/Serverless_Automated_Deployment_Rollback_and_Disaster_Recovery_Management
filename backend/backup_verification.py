"""Read-only operational verification of an AWS Backup recovery point."""

from datetime import UTC, datetime
from typing import Any


def as_time(value: object) -> datetime | None:
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(UTC)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed.astimezone(UTC) if parsed.tzinfo else None
        except ValueError:
            return None
    return None


def evaluate(
    job: dict[str, Any],
    point: dict[str, Any],
    expected_resource: str,
    minimum_retention_days: int,
    now: datetime,
    expected_kms_key_arn: str | None = None,
) -> dict[str, Any]:
    if not expected_resource or minimum_retention_days < 1 or now.tzinfo is None:
        raise ValueError("Invalid verification policy")
    delete_at = as_time((point.get("CalculatedLifecycle") or {}).get("DeleteAt"))
    checks = {
        "job_completed": job.get("State") == "COMPLETED",
        "recovery_point_exists": bool(
            job.get("RecoveryPointArn") and point.get("RecoveryPointArn")
        ),
        "resource_matches": (
            job.get("ResourceArn") == expected_resource
            and point.get("ResourceArn") == expected_resource
        ),
        "point_matches": bool(job.get("RecoveryPointArn"))
        and job.get("RecoveryPointArn") == point.get("RecoveryPointArn"),
        "available_for_restore": point.get("Status") in {"COMPLETED", "AVAILABLE"},
        "retention_remaining": delete_at is not None
        and (delete_at - now).total_seconds() >= minimum_retention_days * 86400,
    }
    operational_pass = all(checks.values())
    if expected_kms_key_arn:
        kms_ok = point.get("EncryptionKeyArn") == expected_kms_key_arn
        checks["encryption_key_matches"] = kms_ok
        encryption_policy = "PASS" if kms_ok else "FAIL"
        policy_status = "PASS" if (operational_pass and kms_ok) else "FAIL"
    else:
        encryption_policy = "NOT_EVALUATED"
        policy_status = "INCOMPLETE"
    return {
        "operational_status": "PASS" if operational_pass else "FAIL",
        "policy_status": policy_status,
        "encryption_policy": encryption_policy,
        "checks": checks,
        "restore_tested": False,
    }
