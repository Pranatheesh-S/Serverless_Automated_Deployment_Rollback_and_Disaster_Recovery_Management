"""Normalized operational history records."""

import hashlib
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

STATUSES = {
    "STARTED",
    "SUCCEEDED",
    "FAILED",
    "STOPPED",
    "TIMED_OUT",
    "ABORTED",
    "ROLLBACK",
    "PENDING",
}
TYPES = {"DEPLOYMENT", "ROLLBACK", "BACKUP", "RECOVERY", "CUTOVER"}


def identifier(value: str) -> str:
    """Keep only an opaque digest of a resource identifier."""
    if not value:
        raise ValueError("Resource identifier required")
    return hashlib.sha256(value.encode()).hexdigest()


def job_id(value: object, kind: str) -> str | None:
    if not isinstance(value, str):
        return None
    pattern = r"d-[A-Z0-9]{8,20}" if kind == "deployment" else None
    if pattern:
        return value if re.fullmatch(pattern, value) else None
    if kind == "job" and re.fullmatch(r"arn:[a-z-]+:states:[a-z0-9-]+:\d{12}:execution:.+", value):
        return hashlib.sha256(value.encode()).hexdigest()
    try:
        return str(UUID(value))
    except ValueError:
        return None


def record(
    event_id: str,
    event_type: str,
    timestamp: str,
    resource: str,
    status: str,
    *,
    deployment_id: object = None,
    backup_job_id: object = None,
    recovery_job_id: object = None,
    retention_days: int = 90,
) -> dict[str, Any]:
    if event_type not in TYPES or status not in STATUSES or retention_days < 1:
        raise ValueError("Invalid history metadata")
    event_id = str(UUID(event_id))
    instant = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if instant.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    instant = instant.astimezone(UTC)
    normalized = instant.isoformat(timespec="microseconds").replace("+00:00", "Z")
    item: dict[str, Any] = {
        "stream": "OPERATIONS",
        "event_key": f"{normalized}#{event_id}",
        "event_id": event_id,
        "event_type": event_type,
        "timestamp": normalized,
        "resource_id": identifier(resource),
        "status": status,
        "expires_at": int((instant + timedelta(days=retention_days)).timestamp()),
    }
    for key, value, kind in (
        ("deployment_id", deployment_id, "deployment"),
        ("backup_job_id", backup_job_id, "job"),
        ("recovery_job_id", recovery_job_id, "job"),
    ):
        clean = job_id(value, kind)
        if clean:
            item[key] = clean
    if status in {"FAILED", "TIMED_OUT", "ABORTED"}:
        item["error_code"] = status
        item["error_detail"] = f"{event_type.title()} operation ended with {status.lower()}."
    return item
