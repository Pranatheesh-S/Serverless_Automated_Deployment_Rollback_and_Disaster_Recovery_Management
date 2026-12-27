"""Extract bounded backup job metadata from AWS Backup events."""

import re
from datetime import UTC, datetime
from typing import Any

from backend.history.model import job_id


def backup_arn(value: object, services: str) -> str | None:
    if not isinstance(value, str) or len(value) > 512:
        return None
    pattern = rf"arn:(?:aws|aws-us-gov|aws-cn):(?:{services}):[a-z0-9-]+:\d{{12}}:[A-Za-z0-9_:/.-]+"
    return value if re.fullmatch(pattern, value) else None


def event_time(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if instant.tzinfo is None:
            return None
        return instant.astimezone(UTC).isoformat().replace("+00:00", "Z")
    except ValueError:
        return None


def backup_metadata(detail: dict[str, Any]) -> dict[str, str]:
    fields = {
        "resource_arn": backup_arn(detail.get("resourceArn"), "dynamodb|backup"),
        "backup_vault_arn": backup_arn(detail.get("backupVaultArn"), "backup"),
        "recovery_point_arn": backup_arn(detail.get("recoveryPointArn"), "backup|dynamodb"),
        "backup_start_time": event_time(detail.get("startDate") or detail.get("creationDate")),
        "backup_completion_time": event_time(detail.get("completionDate")),
    }
    return {key: value for key, value in fields.items() if value is not None}


def valid_backup_job_id(value: object) -> str | None:
    return job_id(value, "job")
