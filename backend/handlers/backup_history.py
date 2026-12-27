"""Read-only backup history API Gateway handler."""

import json
import logging
import os
from functools import lru_cache
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

from backend.history.model import job_id
from backend.history.repository import HistoryRepository

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
BACKUP_STATUSES = {"PENDING", "STARTED", "SUCCEEDED", "FAILED", "STOPPED", "ABORTED"}


@lru_cache
def repository() -> HistoryRepository:
    return HistoryRepository(boto3.resource("dynamodb").Table(os.environ["HISTORY_TABLE_NAME"]))


def response(status: int, body: object) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    try:
        params = event.get("queryStringParameters") or {}
        limit = int(params.get("limit", "50"))
        if not 1 <= limit <= 100:
            raise ValueError("Invalid limit")
        status = params.get("status")
        path_id = (event.get("pathParameters") or {}).get("job_id")
        query_id = params.get("backup_job_id")
        if path_id and query_id and path_id != query_id:
            raise ValueError("Conflicting job IDs")
        supplied_id = path_id or query_id
        clean_id = job_id(supplied_id, "job") if supplied_id else None
        if supplied_id and not clean_id:
            raise ValueError("Invalid backup job ID")
        if status and status not in BACKUP_STATUSES:
            raise ValueError("Invalid backup status")
        page = repository().query(
            limit=limit,
            cursor=params.get("cursor"),
            event_type="BACKUP",
            status=status,
            backup_job_id=clean_id,
            backup_event_kind="BACKUP_JOB",
        )
        return response(200, {"data": page})
    except (ValueError, TypeError):
        return response(400, {"error": {"code": "INVALID_REQUEST", "message": "Invalid query"}})
    except (BotoCoreError, ClientError, KeyError):
        logger.error(json.dumps({"event": "backup_history_unavailable"}))
        return response(503, {"error": {"code": "STORAGE_ERROR", "message": "History unavailable"}})
