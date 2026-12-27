"""Operational history ingestion and internal query entry points."""

import json
import logging
import os
from functools import lru_cache
from typing import Any

import boto3  # type: ignore[import-untyped]

from backend.history.normalize import normalize, normalize_rollback_sns
from backend.history.repository import HistoryRepository

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@lru_cache
def repository() -> HistoryRepository:
    table = os.environ["HISTORY_TABLE_NAME"]
    return HistoryRepository(boto3.resource("dynamodb").Table(table))


def ingest(event: dict[str, Any], context: Any) -> dict[str, int]:
    days = int(os.environ.get("HISTORY_RETENTION_DAYS", "90"))
    if "Records" in event:
        items = []
        for envelope in event["Records"]:
            sns = envelope.get("Sns", {})
            message = json.loads(sns.get("Message", "{}"))
            if (
                not isinstance(message, dict)
                or message.get("eventTriggerName") != "TaskRollbackEvent"
            ):
                continue
            if message.get("deploymentGroupName") != os.environ.get("DEPLOYMENT_GROUP"):
                continue
            items.append(normalize_rollback_sns(message, sns["MessageId"], sns["Timestamp"], days))
    else:
        items = [normalize(event, days)]
    for item in items:
        repository().put(item)
    logger.info(json.dumps({"event": "history_ingested", "count": len(items)}))
    return {"recorded": len(items)}


def query(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Internal invocation only. A future API adapter must establish access separately."""
    return repository().query(
        limit=int(event.get("limit", 50)),
        cursor=event.get("cursor"),
        event_type=event.get("event_type"),
        status=event.get("status"),
        resource_id=event.get("resource_id"),
        deployment_id=event.get("deployment_id"),
        backup_job_id=event.get("backup_job_id"),
        recovery_job_id=event.get("recovery_job_id"),
    )
