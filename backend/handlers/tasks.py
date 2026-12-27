"""API Gateway REST API Lambda entry point."""

import base64
import binascii
import json
import logging
from typing import Any

from backend.tasks.factory import get_service
from backend.tasks.models import InvalidRequest, StorageError, TaskNotFound

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def response(status: int, data: object) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(data),
    }


def parse_body(event: dict[str, Any]) -> object:
    body = event.get("body")
    if not isinstance(body, str):
        raise InvalidRequest("A JSON request body is required")
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body, validate=True).decode("utf-8")
        return json.loads(body)
    except (ValueError, UnicodeError, binascii.Error) as exc:
        raise InvalidRequest("Invalid JSON request body") from exc


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    method = event.get("httpMethod", "")
    resource = event.get("resource", "")
    request_id = getattr(context, "aws_request_id", None)
    logger.info(
        json.dumps(
            {"event": "request", "method": method, "resource": resource, "request_id": request_id}
        )
    )
    try:
        if method == "GET" and resource == "/health":
            return response(200, {"status": "ok"})
        routes = {
            ("POST", "/tasks"),
            ("GET", "/tasks"),
            ("GET", "/tasks/{id}"),
            ("PUT", "/tasks/{id}"),
            ("DELETE", "/tasks/{id}"),
        }
        if (method, resource) not in routes:
            return response(404, {"error": {"code": "NOT_FOUND", "message": "Route not found"}})
        task_id: str = (event.get("pathParameters") or {}).get("id") or ""
        if resource == "/tasks/{id}" and (not isinstance(task_id, str) or not task_id.strip()):
            raise InvalidRequest("Task ID is required")
        service = get_service()
        if method == "POST":
            return response(201, {"data": service.create(parse_body(event))})
        if resource == "/tasks":
            return response(200, {"data": service.list()})
        if method == "GET":
            return response(200, {"data": service.get(task_id)})
        if method == "PUT":
            return response(200, {"data": service.update(task_id, parse_body(event))})
        service.delete(task_id)
        return response(200, {"data": {"task_id": task_id, "deleted": True}})
    except InvalidRequest as exc:
        return response(400, {"error": {"code": "INVALID_REQUEST", "message": str(exc)}})
    except TaskNotFound:
        return response(404, {"error": {"code": "NOT_FOUND", "message": "Task not found"}})
    except StorageError:
        logger.error(json.dumps({"event": "storage_error", "request_id": request_id}))
        return response(503, {"error": {"code": "STORAGE_ERROR", "message": "Storage unavailable"}})
    except Exception:
        logger.error(json.dumps({"event": "internal_error", "request_id": request_id}))
        return response(500, {"error": {"code": "INTERNAL_ERROR", "message": "Internal error"}})
