"""DynamoDB persistence adapter."""

from typing import Any, cast

from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

from backend.tasks.models import StorageError, TaskNotFound


class DynamoTaskRepository:
    def __init__(self, table: Any) -> None:
        self.table = table

    def create(self, task: dict[str, str]) -> None:
        try:
            self.table.put_item(Item=task, ConditionExpression="attribute_not_exists(task_id)")
        except (BotoCoreError, ClientError) as exc:
            raise StorageError from exc

    def get(self, task_id: str) -> dict[str, str]:
        try:
            response = self.table.get_item(Key={"task_id": task_id}, ConsistentRead=True)
        except (BotoCoreError, ClientError) as exc:
            raise StorageError from exc
        if "Item" not in response:
            raise TaskNotFound
        return cast(dict[str, str], response["Item"])

    def list(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        params: dict[str, Any] = {}
        try:
            while True:
                response = self.table.scan(**params)
                items.extend(response.get("Items", []))
                if "LastEvaluatedKey" not in response:
                    return items
                params["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        except (BotoCoreError, ClientError) as exc:
            raise StorageError from exc

    def update(self, task_id: str, changes: dict[str, str]) -> dict[str, str]:
        names = {f"#f{i}": key for i, key in enumerate(changes)}
        values = {f":v{i}": value for i, value in enumerate(changes.values())}
        expression = "SET " + ", ".join(f"#f{i} = :v{i}" for i in range(len(changes)))
        try:
            response = self.table.update_item(
                Key={"task_id": task_id},
                UpdateExpression=expression,
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=values,
                ConditionExpression="attribute_exists(task_id)",
                ReturnValues="ALL_NEW",
            )
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                raise TaskNotFound from exc
            raise StorageError from exc
        except BotoCoreError as exc:
            raise StorageError from exc
        return cast(dict[str, str], response["Attributes"])

    def delete(self, task_id: str) -> None:
        try:
            self.table.delete_item(
                Key={"task_id": task_id}, ConditionExpression="attribute_exists(task_id)"
            )
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                raise TaskNotFound from exc
            raise StorageError from exc
        except BotoCoreError as exc:
            raise StorageError from exc
