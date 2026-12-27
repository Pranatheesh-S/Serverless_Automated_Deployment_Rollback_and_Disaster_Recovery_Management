"""Convert supported service events into minimal history records."""

from typing import Any

from backend.history.backup_metadata import backup_metadata
from backend.history.model import record

STATE_MAP = {
    "START": "STARTED",
    "STARTED": "STARTED",
    "RUNNING": "STARTED",
    "INPROGRESS": "STARTED",
    "SUCCESS": "SUCCEEDED",
    "SUCCEEDED": "SUCCEEDED",
    "COMPLETED": "SUCCEEDED",
    "FAILURE": "FAILED",
    "FAILED": "FAILED",
    "STOP": "STOPPED",
    "STOPPED": "STOPPED",
    "TIMED_OUT": "TIMED_OUT",
    "ABORTED": "ABORTED",
    "EXPIRED": "FAILED",
    "CREATED": "PENDING",
    "PENDING": "PENDING",
    "QUEUED": "PENDING",
}


def normalize(event: dict[str, Any], retention_days: int = 90) -> dict[str, Any]:
    source = event.get("source")
    kind = event.get("detail-type")
    detail = event.get("detail") or {}
    event_id = event["id"]
    timestamp = event["time"]
    raw_status = str(detail.get("state") or detail.get("status") or "").upper()
    status = STATE_MAP.get(raw_status)
    if status is None:
        raise ValueError("Unsupported event state")
    if source == "aws.codedeploy" and kind == "CodeDeploy Deployment State-change Notification":
        return record(
            event_id,
            "DEPLOYMENT",
            timestamp,
            str(detail.get("deploymentGroup", "")),
            status,
            deployment_id=detail.get("deploymentId"),
            retention_days=retention_days,
        )
    if source == "aws.backup" and kind in {
        "Backup Job State Change",
        "Copy Job State Change",
        "Restore Job State Change",
    }:
        restore = kind == "Restore Job State Change"
        resource = (
            detail.get("resourceArn")
            or detail.get("createdResourceArn")
            or detail.get("backupVaultArn")
        )
        if not resource and restore and detail.get("restoreJobId"):
            resource = "restore-job:" + str(detail["restoreJobId"])
        item = record(
            event_id,
            "RECOVERY" if restore else "BACKUP",
            timestamp,
            str(resource or ""),
            status,
            backup_job_id=detail.get("backupJobId") or detail.get("copyJobId"),
            recovery_job_id=detail.get("restoreJobId"),
            retention_days=retention_days,
        )
        if kind == "Backup Job State Change":
            item.update(backup_metadata(detail))
            item["backup_status"] = raw_status
            item["backup_event_kind"] = "BACKUP_JOB"
        elif kind == "Copy Job State Change":
            item["backup_event_kind"] = "COPY_JOB"
        return item
    if source == "aws.states" and kind == "Step Functions Execution Status Change":
        return record(
            event_id,
            "RECOVERY",
            timestamp,
            str(detail.get("stateMachineArn", "")),
            status,
            recovery_job_id=detail.get("executionId"),
            retention_days=retention_days,
        )
    raise ValueError("Unsupported event")


def normalize_rollback_sns(
    message: dict[str, Any], message_id: str, timestamp: str, retention_days: int = 90
) -> dict[str, Any]:
    if message.get("eventTriggerName") != "TaskRollbackEvent":
        raise ValueError("Not a rollback notification")
    return record(
        message_id,
        "ROLLBACK",
        timestamp,
        str(message.get("deploymentGroupName", "")),
        "ROLLBACK",
        deployment_id=message.get("deploymentId"),
        retention_days=retention_days,
    )
