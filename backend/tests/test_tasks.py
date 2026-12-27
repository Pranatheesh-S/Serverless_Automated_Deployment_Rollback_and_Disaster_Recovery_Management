import json
from typing import Any
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from backend.handlers.tasks import lambda_handler
from backend.tasks.models import StorageError, TaskNotFound
from backend.tasks.repository import DynamoTaskRepository
from backend.tasks.service import TaskService


def invoke(method: str, resource: str, **kwargs: object) -> tuple[int, Any]:
    result = lambda_handler({"httpMethod": method, "resource": resource, **kwargs}, None)
    return result["statusCode"], json.loads(result["body"])


def test_create_and_defaults() -> None:
    repo = Mock()
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        status, body = invoke("POST", "/tasks", body='{"title":"First"}')
    assert status == 201
    task = repo.create.call_args.args[0]
    assert task["title"] == "First"
    assert task["status"] == "TODO"
    assert task["created_at"] == task["updated_at"]
    assert body["data"]["task_id"] == task["task_id"]


@pytest.mark.parametrize(
    "body", ["{", "null", "{}", '{"title":""}', '{"title":"x","status":"BAD"}']
)
def test_invalid_create(body: str) -> None:
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(Mock())):
        assert invoke("POST", "/tasks", body=body)[0] == 400


def test_read_missing_and_storage_failure() -> None:
    repo = Mock()
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        repo.get.side_effect = TaskNotFound()
        assert invoke("GET", "/tasks/{id}", pathParameters={"id": "x"})[0] == 404
        repo.get.side_effect = StorageError()
        status, body = invoke("GET", "/tasks/{id}", pathParameters={"id": "x"})
        assert status == 503
        assert body["error"]["code"] == "STORAGE_ERROR"


def test_list_update_delete_and_health() -> None:
    repo = Mock()
    repo.list.return_value = [{"task_id": "x"}]
    repo.update.return_value = {"task_id": "x", "status": "DONE"}
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        assert invoke("GET", "/tasks")[0] == 200
        assert (
            invoke("PUT", "/tasks/{id}", pathParameters={"id": "x"}, body='{"status":"DONE"}')[0]
            == 200
        )
        assert repo.update.call_args.args[1]["status"] == "DONE"
        assert invoke("DELETE", "/tasks/{id}", pathParameters={"id": "x"})[0] == 200
        repo.delete.assert_called_once_with("x")
    assert invoke("GET", "/health")[0] == 200


def test_missing_id() -> None:
    assert invoke("GET", "/tasks/{id}")[0] == 400


def test_repository_scan_pagination() -> None:
    table = Mock()
    table.scan.side_effect = [
        {"Items": [{"task_id": "a"}], "LastEvaluatedKey": {"task_id": "a"}},
        {"Items": [{"task_id": "b"}]},
    ]
    assert len(DynamoTaskRepository(table).list()) == 2
    assert table.scan.call_args.kwargs["ExclusiveStartKey"] == {"task_id": "a"}


def test_repository_missing_delete() -> None:
    table = Mock()
    table.delete_item.side_effect = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException"}}, "DeleteItem"
    )
    with pytest.raises(TaskNotFound):
        DynamoTaskRepository(table).delete("x")


def test_update_missing_returns_not_found() -> None:
    repo = Mock()
    repo.update.side_effect = TaskNotFound()
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        status, body = invoke(
            "PUT", "/tasks/{id}", pathParameters={"id": "missing"}, body='{"title":"Updated"}'
        )
    assert status == 404
    assert body["error"]["code"] == "NOT_FOUND"


def test_delete_storage_failure_returns_generic_error() -> None:
    repo = Mock()
    repo.delete.side_effect = StorageError("internal detail")
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        status, body = invoke("DELETE", "/tasks/{id}", pathParameters={"id": "x"})
    assert status == 503
    assert body == {"error": {"code": "STORAGE_ERROR", "message": "Storage unavailable"}}


def test_health_does_not_require_storage() -> None:
    with patch("backend.handlers.tasks.get_service", side_effect=RuntimeError):
        assert invoke("GET", "/health") == (200, {"status": "ok"})


def test_update_rejects_generated_fields() -> None:
    repo = Mock()
    with patch("backend.handlers.tasks.get_service", return_value=TaskService(repo)):
        status, _ = invoke(
            "PUT", "/tasks/{id}", pathParameters={"id": "x"}, body='{"task_id":"other"}'
        )
    assert status == 400
    repo.update.assert_not_called()
