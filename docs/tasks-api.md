# Task API

The SAM template defines a REST API at stage `v1`. Responses are JSON. Successful task operations return `{"data": ...}`. Errors return `{"error":{"code":"...","message":"..."}}`.

| Method | Path | Result |
| --- | --- | --- |
| POST | /tasks | Create a task, 201 |
| GET | /tasks | List tasks, 200 |
| GET | /tasks/{id} | Read a task, 200 |
| PUT | /tasks/{id} | Update supplied fields, 200 |
| DELETE | /tasks/{id} | Delete a task, 200 |
| GET | /health | Process health, 200 |

## Input

POST and PUT accept a JSON object. Create requires a title of 1–200 characters. Description is optional, up to 2,000 characters. Status is TODO, IN_PROGRESS or DONE. Defaults are an empty description and TODO. PUT accepts one or more of these fields.

```json
{"title":"Prepare release","description":"Review the release checklist","status":"TODO"}
```

The service generates task_id, created_at and updated_at. Timestamps use UTC ISO 8601. The client cannot set these fields.

## Errors

- 400 INVALID_REQUEST — invalid JSON or fields
- 404 NOT_FOUND — missing task or route
- 503 STORAGE_ERROR — DynamoDB operation failed
- 500 INTERNAL_ERROR — unexpected failure

The health endpoint checks the handler only. It does not probe DynamoDB.

## Storage

The table uses task_id as its partition key. Listing scans all pages and returns the complete result, suitable for small portfolio datasets. Larger deployments should introduce a bounded paginated API.

## Local configuration

Set TASK_TABLE_NAME to the table name when running the handler against an approved environment. The SAM template supplies it from the table resource. Unit tests use mocks and require no AWS access.