"""DynamoDB history storage and bounded queries."""

import base64
import binascii
import json
from typing import Any, cast

from boto3.dynamodb.conditions import Attr, Key  # type: ignore[import-untyped]


def encode_cursor(key: dict[str, str]) -> str:
    return base64.urlsafe_b64encode(json.dumps(key).encode()).decode()


def decode_cursor(cursor: str, stream: str = "OPERATIONS") -> dict[str, str]:
    try:
        if len(cursor) > 1024:
            raise ValueError
        key = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        if (
            not isinstance(key, dict)
            or set(key) != {"stream", "event_key"}
            or key["stream"] != stream
            or not isinstance(key["event_key"], str)
            or len(key["event_key"]) > 100
        ):
            raise ValueError
        return cast(dict[str, str], key)
    except (ValueError, TypeError, binascii.Error) as exc:
        raise ValueError("Invalid cursor") from exc


class HistoryRepository:
    def __init__(self, table: Any) -> None:
        self.table = table

    def put(self, item: dict[str, Any]) -> None:
        from botocore.exceptions import ClientError  # type: ignore[import-untyped]

        try:
            self.table.put_item(Item=item, ConditionExpression="attribute_not_exists(event_key)")
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") != "ConditionalCheckFailedException":
                raise

    def query(
        self,
        *,
        limit: int = 50,
        cursor: str | None = None,
        event_type: str | None = None,
        status: str | None = None,
        resource_id: str | None = None,
        deployment_id: str | None = None,
        backup_job_id: str | None = None,
        recovery_job_id: str | None = None,
        backup_event_kind: str | None = None,
        stream: str = "OPERATIONS",
    ) -> dict[str, Any]:
        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100")
        if stream not in {"OPERATIONS", "REPORTS"}:
            raise ValueError("Invalid stream")
        params: dict[str, Any] = {
            "KeyConditionExpression": Key("stream").eq(stream),
            "Limit": limit,
            "ScanIndexForward": False,
        }
        if cursor:
            params["ExclusiveStartKey"] = decode_cursor(cursor, stream)
        filters = []
        for name, value in (
            ("event_type", event_type),
            ("status", status),
            ("resource_id", resource_id),
            ("deployment_id", deployment_id),
            ("backup_job_id", backup_job_id),
            ("recovery_job_id", recovery_job_id),
            ("backup_event_kind", backup_event_kind),
        ):
            if value is not None:
                filters.append(Attr(name).eq(value))
        if filters:
            combined = filters[0]
            for expression in filters[1:]:
                combined &= expression
            params["FilterExpression"] = combined
        result = self.table.query(**params)
        last_key = result.get("LastEvaluatedKey")
        items = [
            {k: v for k, v in item.items() if k not in {"stream", "event_key", "expires_at"}}
            for item in result.get("Items", [])
        ]
        return {"items": items, "next_cursor": encode_cursor(last_key) if last_key else None}
