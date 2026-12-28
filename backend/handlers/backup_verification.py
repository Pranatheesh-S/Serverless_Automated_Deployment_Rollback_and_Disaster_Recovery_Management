"""Read-only verifier for a configured application table."""

import os
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any
from uuid import UUID

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

from backend.backup_verification import evaluate


@lru_cache
def backup_client() -> Any:
    return boto3.client("backup")


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    job_id = str(UUID(event["backup_job_id"]))
    expected = os.environ["EXPECTED_TABLE_ARN"]
    expected_kms = os.environ.get("EXPECTED_KMS_KEY_ARN") or None
    minimum = int(os.environ.get("MIN_RETENTION_DAYS", "1"))
    client = backup_client()
    try:
        job = client.describe_backup_job(BackupJobId=job_id)
        if job.get("ResourceArn") != expected or job.get("State") != "COMPLETED":
            return {
                "backup_job_id": job_id,
                "operational_status": "FAIL",
                "policy_status": "INCOMPLETE",
                "encryption_policy": "NOT_EVALUATED",
                "reason": "JOB_NOT_COMPLETED_OR_RESOURCE_MISMATCH",
                "restore_tested": False,
            }
        vault = job.get("BackupVaultName")
        arn = job.get("RecoveryPointArn")
        if not vault or not arn:
            return {
                "backup_job_id": job_id,
                "operational_status": "FAIL",
                "policy_status": "INCOMPLETE",
                "encryption_policy": "NOT_EVALUATED",
                "reason": "RECOVERY_POINT_MISSING",
                "restore_tested": False,
            }
        point = client.describe_recovery_point(BackupVaultName=vault, RecoveryPointArn=arn)
    except (BotoCoreError, ClientError):
        return {
            "backup_job_id": job_id,
            "operational_status": "FAIL",
            "policy_status": "INCOMPLETE",
            "encryption_policy": "NOT_EVALUATED",
            "reason": "BACKUP_LOOKUP_FAILED",
            "restore_tested": False,
        }
    return {
        "backup_job_id": job_id,
        **evaluate(job, point, expected, minimum, datetime.now(UTC), expected_kms),
    }
