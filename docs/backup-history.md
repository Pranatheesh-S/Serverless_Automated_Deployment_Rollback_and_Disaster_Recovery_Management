# Backup job monitoring and history

## Flow

AWS Backup emits job state changes through EventBridge. The backup stack's `BackupHistoryWriter` invokes the existing history ingestion handler. It writes one normalized record per event to the operational history table. The same stack routes terminal backup states to the supplied SNS topic.

The history stack continues to ingest copy events. Backup job ingestion belongs to the backup stack. Update the related templates together in an approved environment.

## Recorded fields

Backup job records include the job ID, resource ARN, vault ARN, status, recovery point ARN and available timestamps. A start time uses the event's start date when present, otherwise its creation date as a proxy. AWS Backup events do not always provide a distinct execution start time. Completion time and recovery point ARN can be absent until the job completes.

Failure records contain a standardized error code and summary. Raw status messages are excluded because they can contain unbounded operational details. Review the AWS Backup job's status message when investigating a failure.

EventBridge retries can redeliver an event. The history table's conditional write deduplicates the same timestamp and event ID. Distinct state-change events for one job are retained as separate records.

## Read-only API

The task API template adds these routes

- `GET /backups/history`
- `GET /backups/history/{job_id}`

Both accept `limit` from 1 to 100, `cursor` from the previous response and an optional normalized `status`. The list route also accepts `backup_job_id`. Results are newest first. An empty page can still have a next cursor because filtering follows the DynamoDB read.

Responses use `{"data":{"items":[],"next_cursor":null}}`. Invalid queries return 400 and unavailable storage returns 503.

The task stack requires the existing history table name and history reader role ARN as parameters. The current task API has no authentication configured. Review access to operational metadata before any deployment. The pipeline template forwards the new parameters.

## Failed backup troubleshooting

1. Find the failed job ID and timestamp in the history or SNS notification.
2. Review the job's status and status message in AWS Backup.
3. Check the plan's schedule, selected table, vault and job state. Confirm whether a recovery point was created.
4. Review the history writer's logs and EventBridge delivery status if the history is missing.
5. Check SNS delivery and subscription status if a notification is missing.

EventBridge delivery is best effort. A missing event is not evidence of a successful backup. Reconcile against AWS Backup job history when needed.

## Local checks

```powershell
python -m pytest
python -m ruff check .
python -m mypy
```

No live AWS requests are made by these tests. Live job delivery and API behavior remain unverified.