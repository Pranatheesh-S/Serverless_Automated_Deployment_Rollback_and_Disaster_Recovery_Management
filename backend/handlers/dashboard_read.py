"""Read-only dashboard API Gateway proxy handler. Routing is not deployed."""

import json
import logging
import os
from functools import lru_cache
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

from backend.history.model import STATUSES
from backend.history.repository import HistoryRepository

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

ROUTES: dict[str, str | None] = {
    "/dashboard/deployments": "DEPLOYMENT",
    "/dashboard/rollbacks": "ROLLBACK",
    "/dashboard/backups": "BACKUP",
    "/dashboard/recoveries": "RECOVERY",
    "/dashboard/audit": None,
}
PUBLIC_FIELDS = {"event_id", "event_type", "timestamp", "status", "error_code", "error_detail"}


@lru_cache
def repository() -> HistoryRepository:
    return HistoryRepository(boto3.resource("dynamodb").Table(os.environ["HISTORY_TABLE_NAME"]))


@lru_cache
def dynamodb_client() -> Any:
    return boto3.client("dynamodb")


def response(status: int, body: object) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    if event.get("httpMethod") != "GET":
        return response(405, {"error": {"code": "METHOD_NOT_ALLOWED", "message": "Read-only API"}})
    route = event.get("resource")
    if route == "/dashboard/health":
        if event.get("queryStringParameters"):
            return response(400, {"error": {"code": "INVALID_REQUEST", "message": "Invalid query"}})
        try:
            table = dynamodb_client().describe_table(TableName=os.environ["TASK_TABLE_NAME"])[
                "Table"
            ]
            healthy = table.get("TableStatus") == "ACTIVE"
            return response(
                200 if healthy else 503,
                {
                    "data": {
                        "status": "operational" if healthy else "degraded",
                        "scope": "task_table",
                    }
                },
            )
        except (BotoCoreError, ClientError, KeyError):
            return response(
                503, {"error": {"code": "HEALTH_UNAVAILABLE", "message": "Health unavailable"}}
            )
    if route not in ROUTES and route != "/dashboard/reports":
        return response(404, {"error": {"code": "NOT_FOUND", "message": "Route not found"}})
    try:
        params = event.get("queryStringParameters") or {}
        if set(params) - {"limit", "cursor", "status"}:
            raise ValueError
        limit = int(params.get("limit", "50"))
        if not 1 <= limit <= 100:
            raise ValueError
        status = params.get("status")
        if status is not None and status not in STATUSES:
            raise ValueError
        if route == "/dashboard/reports":
            if status is not None:
                raise ValueError
            page = repository().query(limit=limit, cursor=params.get("cursor"), stream="REPORTS")
            fields = {
                "report_id",
                "request_id",
                "timestamp",
                "status",
                "validation",
                "sample_count",
            }
        else:
            page = repository().query(
                limit=limit, cursor=params.get("cursor"), event_type=ROUTES[route], status=status
            )
            fields = PUBLIC_FIELDS
        items = [
            {
                key: int(value) if key == "sample_count" else value
                for key, value in item.items()
                if key in fields
            }
            for item in page["items"]
        ]
        return response(200, {"data": {"items": items, "next_cursor": page["next_cursor"]}})
    except (ValueError, TypeError):
        return response(400, {"error": {"code": "INVALID_REQUEST", "message": "Invalid query"}})
    except (BotoCoreError, ClientError, KeyError):
        logger.error(json.dumps({"event": "dashboard_history_unavailable"}))
        return response(503, {"error": {"code": "STORAGE_ERROR", "message": "History unavailable"}})
