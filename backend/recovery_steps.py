"""Recovery workflow operations. Each handler is a separate Lambda entry point."""

import hashlib
import os
from functools import lru_cache
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from backend.history.model import record
from backend.history.repository import HistoryRepository


@lru_cache
def client(service: str) -> Any:
    return boto3.client(service)


@lru_cache
def table(name: str) -> Any:
    return boto3.resource("dynamodb").Table(os.environ[name])


def receive(event: dict[str, Any], context: Any) -> dict[str, Any]:
    request_id = str(UUID(event["request_id"]))
    point = event["recovery_point_arn"]
    if not isinstance(point, str) or not point.startswith("arn:") or len(point) > 512:
        raise ValueError("Invalid recovery point")
    return {
        "request_id": request_id,
        "recovery_point_arn": point,
        "execution_id": event["execution_id"],
    }


def authorization_pending(event: dict[str, Any], context: Any) -> dict[str, Any]:
    # No administrator authorization integration is configured in this scaffold.
    return {"authorized": False}


def acquire(event: dict[str, Any], context: Any) -> dict[str, Any]:
    locks = table("REQUEST_TABLE")
    key = event["request_id"]
    owner = event["execution_id"]
    try:
        locks.put_item(
            Item={"request_id": key, "owner": owner},
            ConditionExpression="attribute_not_exists(request_id)",
        )
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ConditionalCheckFailedException":
            raise
        existing = locks.get_item(Key={"request_id": key}, ConsistentRead=True).get("Item", {})
        if existing.get("owner") != owner:
            raise ValueError("Duplicate recovery request") from exc
    return event


def inspect_point(event: dict[str, Any], context: Any) -> dict[str, Any]:
    expected = os.environ["EXPECTED_TABLE_ARN"]
    vault = os.environ["BACKUP_VAULT_NAME"]
    point = client("backup").describe_recovery_point(
        BackupVaultName=vault, RecoveryPointArn=event["recovery_point_arn"]
    )
    if point.get("ResourceArn") != expected or point.get("Status") not in {
        "AVAILABLE",
        "COMPLETED",
    }:
        raise ValueError("Recovery point does not match the configured source")
    if point.get("RecoveryPointArn") != event["recovery_point_arn"]:
        raise ValueError("Recovery point mismatch")
    return event


def restore_name(request_id: str, source_arn: str) -> str:
    name = "dr-restore-" + UUID(request_id).hex
    source_name = source_arn.rsplit("/", 1)[-1]
    if name == source_name:
        raise ValueError("Restore target must differ from source")
    return name


def start_restore(event: dict[str, Any], context: Any) -> dict[str, Any]:
    # Recheck the recovery point immediately before starting the restore.
    inspect_point(event, context)
    name = restore_name(event["request_id"], os.environ["EXPECTED_TABLE_ARN"])
    try:
        client("dynamodb").describe_table(TableName=name)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "ResourceNotFoundException":
            raise
    else:
        # A retry may follow a successful StartRestoreJob response loss.
        # Do not adopt or overwrite an existing table.
        raise ValueError("Restore target already exists")
    token = hashlib.sha256(event["request_id"].encode()).hexdigest()[:32]
    result = client("backup").start_restore_job(
        RecoveryPointArn=event["recovery_point_arn"],
        Metadata={"TargetTableName": name},
        IamRoleArn=os.environ["RESTORE_ROLE_ARN"],
        IdempotencyToken=token,
    )
    return {**event, "restore_job_id": result["RestoreJobId"], "restored_table": name}


def poll_restore(event: dict[str, Any], context: Any) -> dict[str, Any]:
    job = client("backup").describe_restore_job(RestoreJobId=event["restore_job_id"])
    status = job["Status"]
    if status in {"FAILED", "ABORTED"}:
        raise ValueError("Restore job failed")
    return {**event, "restore_status": status}


def validate_table(event: dict[str, Any], context: Any) -> dict[str, Any]:
    expected_name = restore_name(event["request_id"], os.environ["EXPECTED_TABLE_ARN"])
    if event.get("restored_table") != expected_name:
        raise ValueError("Unexpected restore target")
    description = client("dynamodb").describe_table(TableName=expected_name)["Table"]
    if description["TableStatus"] != "ACTIVE":
        return {**event, "table_ready": False}
    keys = description.get("KeySchema", [])
    if not any(
        key.get("AttributeName") == "task_id" and key.get("KeyType") == "HASH" for key in keys
    ):
        raise ValueError("Restored table has an unexpected key schema")
    sample = client("dynamodb").scan(TableName=expected_name, Limit=10).get("Items", [])
    if any("task_id" not in item or "title" not in item for item in sample):
        raise ValueError("Restored task sample is invalid")
    return {**event, "table_ready": True, "sample_count": len(sample)}


def report(event: dict[str, Any], context: Any) -> dict[str, Any]:
    if event.get("restore_status") != "COMPLETED" or not event.get("table_ready"):
        raise ValueError("Restore validation incomplete")
    return {
        "request_id": event["request_id"],
        "recovery_point_arn": event["recovery_point_arn"],
        "restore_job_id": event["restore_job_id"],
        "restored_table": event["restored_table"],
        "validation": "TABLE_ACTIVE_AND_SAMPLE_CHECKED",
        "sample_count": event.get("sample_count", 0),
        "approval": "PENDING",
        "cutover": "NOT_PERFORMED",
    }


def record_history(event: dict[str, Any], context: Any) -> dict[str, Any]:
    timestamp = event["timestamp"]
    event_id = str(uuid5(NAMESPACE_URL, event["execution_id"] + ":restore-validated"))
    item = record(
        event_id,
        "RECOVERY",
        timestamp,
        event["restored_table"],
        "STARTED",
        recovery_job_id=event["restore_job_id"],
    )
    repo = HistoryRepository(table("HISTORY_TABLE_NAME"))
    repo.put(item)
    report = event["report"]
    repo.put(
        {
            "stream": "REPORTS",
            "event_key": item["event_key"],
            "report_id": event_id,
            "timestamp": item["timestamp"],
            "request_id": str(UUID(report["request_id"])),
            "status": "VALIDATED",
            "validation": "TABLE_ACTIVE_AND_SAMPLE_CHECKED",
            "sample_count": int(report["sample_count"]),
        }
    )
    return event
