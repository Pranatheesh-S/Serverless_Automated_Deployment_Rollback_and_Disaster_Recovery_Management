"""Task input validation and domain errors."""

from typing import Any


class InvalidRequest(ValueError):
    pass


class TaskNotFound(Exception):
    pass


class StorageError(Exception):
    pass


def validate_task(body: Any, *, partial: bool = False) -> dict[str, str]:
    if not isinstance(body, dict) or not body:
        raise InvalidRequest("A nonempty JSON object is required")
    allowed = {"title", "description", "status"}
    if set(body) - allowed:
        raise InvalidRequest("Unexpected task fields")
    if not partial and "title" not in body:
        raise InvalidRequest("title is required")
    result: dict[str, str] = {}
    for key, value in body.items():
        if not isinstance(value, str):
            raise InvalidRequest(f"{key} must be a string")
        value = value.strip()
        if key == "title" and not 1 <= len(value) <= 200:
            raise InvalidRequest("title must contain 1–200 characters")
        if key == "description" and len(value) > 2000:
            raise InvalidRequest("description exceeds 2000 characters")
        if key == "status" and value not in {"TODO", "IN_PROGRESS", "DONE"}:
            raise InvalidRequest("status must be TODO, IN_PROGRESS or DONE")
        result[key] = value
    return result
