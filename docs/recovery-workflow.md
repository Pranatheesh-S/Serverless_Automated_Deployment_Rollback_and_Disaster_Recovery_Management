# Recovery workflow

## Status

`template-recovery.yaml` and `workflows/recovery.asl.json` define a local Step Functions recovery scaffold. It has not been deployed or run against AWS.

The authorization step deliberately returns false. The workflow stops and notifies the operator at that point. Administrator authorization, approval callbacks, controlled cutover and encryption-policy integration remain pending. There is no automatic cutover implementation. The workflow must remain blocked until those integrations are reviewed and implemented.

## Planned execution

A request contains a UUID `request_id` and `recovery_point_arn`. Step Functions supplies its execution ID. The request is checked, then the authorization gate must approve it. A conditional DynamoDB write reserves the request ID for one execution.

The inspection step compares the recovery point's source with the configured table ARN and checks its status in the configured vault. The restore step rechecks the point and derives a new `dr-restore-<uuid>` table name. It rejects the source name and any existing target table. AWS Backup creates the separate table.

The workflow polls the restore job, checks the new table's state and key schema, and reads a small sample. This checks basic readability and required fields. It does not prove complete data equivalence. The report identifies the restore job and table, marks approval pending and records a validation event in the history table.

The review notification leaves routing unchanged. A future approval and cutover integration must be explicit. The current ReviewRequired state ends the execution with the report after notification.

## Failure handling

Transient Lambda service errors are retried with backoff. Task errors route to a failure notification and a failed execution. The workflow has a two-hour timeout. A restore may continue after workflow timeout, so inspect the restore job before starting another request.

Request reservations are retained. Review a prior execution and any restore job before handling a repeated request. A lost response after restore submission can leave a new table present; the next attempt refuses to adopt or overwrite it. Resolve that case manually. Cleanup and reservation lifecycle require an approved operational procedure.

## Regional and operational scope

Deploying a future approved stack in the recovery Region would require a recovery point and vault there, the expected source ARN, existing execution roles, an existing notification topic and an existing log group. The template enables workflow execution logging without execution data. It references the configured roles and log group. No live integration has been validated.

## Local checks

```powershell
python -m pytest backend/tests/test_recovery_steps.py
python -m pytest
python -m ruff check .
python -m mypy
```

Tests mock all service calls. Any restore, resource creation or cutover requires explicit approval.