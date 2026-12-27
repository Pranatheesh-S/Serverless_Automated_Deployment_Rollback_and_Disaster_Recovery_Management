"""Construct the configured DynamoDB adapter on demand."""

import os
from functools import lru_cache

import boto3  # type: ignore[import-untyped]

from backend.tasks.repository import DynamoTaskRepository
from backend.tasks.service import TaskService


@lru_cache
def get_service() -> TaskService:
    table_name = os.environ.get("TASK_TABLE_NAME", "").strip()
    if not table_name:
        raise RuntimeError("TASK_TABLE_NAME is required")
    return TaskService(DynamoTaskRepository(boto3.resource("dynamodb").Table(table_name)))
