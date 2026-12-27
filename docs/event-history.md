# Operational event history

## Components

`template-history.yaml` defines an on-demand DynamoDB history table, an ingestion Lambda and an internal query Lambda. It references existing role and notification topic inputs. The template is local and has not been deployed.

EventBridge routes CodeDeploy, backup, copy, restore and Standard Step Functions execution events to ingestion. The task stack's dedicated `TaskRollbackEvent` SNS trigger identifies rollback notifications. The shared topic may carry other notifications, which the handler ignores. Backup and copy events are scoped to the supplied table ARN. Restore events include DynamoDB restores across the Region.

## Record format

| Field | Meaning |
| --- | --- |
| event_id | EventBridge event ID or SNS message ID |
| event_type | DEPLOYMENT, ROLLBACK, BACKUP or RECOVERY |
| timestamp | UTC ISO 8601 event time |
| resource_id | SHA-256 digest of the resource identifier |
| deployment_id | CodeDeploy deployment ID when present |
| backup_job_id | Backup or copy job ID when present |
| recovery_job_id | Restore job ID or digest of a Step Functions execution ARN |
| status | Normalized operation state |
| error_code | Failure category when applicable |
| error_detail | Fixed summary derived from operation type and status |

Raw event bodies, free-form error messages and user data are not stored. Resource digests support correlation with the same input identifier and are not encryption. A restore without a resource ARN uses its restore job identifier for correlation. The dashboard type definitions live in `frontend/src/types/history.ts`.

## Query contract

The internal query Lambda accepts a JSON object such as

```json
{"limit": 50, "event_type": "BACKUP", "status": "FAILED"}
```

Optional filters include `resource_id`, `deployment_id`, `backup_job_id` and `recovery_job_id`. The response contains `items` and `next_cursor`. Pass the cursor with the same filters to continue. Limits range from 1 to 100 evaluated items. DynamoDB applies filters after reading, so a page can be empty while a cursor is still present. Results are newest first.

The query function has no public API route. A future dashboard API adapter must provide its own access controls and translate its request to this internal contract.

## Storage and retention

The partition key is `stream` and the sort key is `event_key`, composed of a normalized timestamp and event ID. Conditional writes make repeat delivery of the same event idempotent. The default TTL is 90 days from event time. DynamoDB TTL deletion is asynchronous, so expired records can remain visible until deletion.

A single stream suits low-volume portfolio use. Higher volume can require time buckets or separate indexes. Filters do not reduce read capacity consumed. Review read/write usage and storage before expanding retention. Table retention on stack deletion is enabled, so retained data can continue to incur charges.

EventBridge service delivery is best effort. Live delivery, retries and SNS integration remain unverified. A production design should evaluate reconciliation and failed-delivery handling.

## Local verification

```powershell
python -m pytest
python -m ruff check .
python -m mypy
npm.cmd --prefix frontend run typecheck
```

No AWS deployment or live event invocation is part of these checks.