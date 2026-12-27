# Dashboard read API contract

## Status

The read-only Lambda handler accepts API Gateway REST proxy events. `template-dashboard-read.yaml` defines the function with existing table and role inputs. It has no public API Gateway routes. Authentication, administrator actions and live routing remain unimplemented.

## Routes

| Method | Route | Result |
| --- | --- | --- |
| GET | /dashboard/health | Task table availability, scoped health |
| GET | /dashboard/deployments | Deployment events |
| GET | /dashboard/rollbacks | Rollback events |
| GET | /dashboard/backups | Backup and copy events |
| GET | /dashboard/recoveries | Recovery events |
| GET | /dashboard/reports | Stored validation reports |
| GET | /dashboard/audit | Operational event history |

History routes accept `limit` from 1 to 100, `cursor` from the previous page and an optional normalized `status`. Reports accept limit and cursor. Responses contain `data.items` and `data.next_cursor`. Filtering can yield an empty page with a next cursor.

The handler returns selected fields and omits resource ARNs, table names and raw event messages. Health checks the task table state only. It does not establish end-to-end application health.

The recovery workflow's validation step now records a report in the history table's `REPORTS` stream. Reports appear only after a successful future validation run. Existing event history remains in the `OPERATIONS` stream.

## Administrative actions

Recovery request creation, approval and manual rollback endpoints remain disabled. The recovery authorization gate stays closed. No administrative action is exposed by the read handler.

## Local checks

```powershell
python -m pytest backend/tests/test_dashboard_read.py
python -m pytest
python -m ruff check .
python -m mypy
```

Tests use mocked storage and service responses. No AWS resources are created or modified.