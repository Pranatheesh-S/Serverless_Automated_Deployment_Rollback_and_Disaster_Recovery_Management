"""Task business operations."""

from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from backend.tasks.models import validate_task


class TaskRepository(Protocol):
    def create(self, task: dict[str, str]) -> None: ...
    def get(self, task_id: str) -> dict[str, str]: ...
    def list(self) -> list[dict[str, str]]: ...
    def update(self, task_id: str, changes: dict[str, str]) -> dict[str, str]: ...
    def delete(self, task_id: str) -> None: ...


class TaskService:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    def create(self, body: object) -> dict[str, str]:
        fields = validate_task(body)
        now = datetime.now(UTC).isoformat()
        task = {
            "task_id": str(uuid4()),
            "title": fields["title"],
            "description": fields.get("description", ""),
            "status": fields.get("status", "TODO"),
            "created_at": now,
            "updated_at": now,
        }
        self.repository.create(task)
        return task

    def update(self, task_id: str, body: object) -> dict[str, str]:
        changes = validate_task(body, partial=True)
        changes["updated_at"] = datetime.now(UTC).isoformat()
        return self.repository.update(task_id, changes)

    def get(self, task_id: str) -> dict[str, str]:
        return self.repository.get(task_id)

    def list(self) -> list[dict[str, str]]:
        return self.repository.list()

    def delete(self, task_id: str) -> None:
        self.repository.delete(task_id)
