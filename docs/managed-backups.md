# Managed DynamoDB backups

## Design

`template-backup.yaml` defines a separate regional AWS Backup stack. It assigns the supplied application table ARN to a scheduled plan and stores recovery points in the managed vault. The default schedule is daily at 02:00 UTC with 35-day retention. Adjust the schedule and retention to the recovery objectives and budget.

The optional `RecoveryVaultArn` adds a copy action to an existing destination vault. Leave it empty for local backups only. Cross-Region copies depend on AWS Backup support and the account's DynamoDB advanced backup settings. A copy is a recovery point, and its availability depends on successful copy completion.

EventBridge forwards backup completion and failure states to the supplied SNS topic. The history writer records backup and copy events in the existing operational history table. If the history stack already consumes the same events, conditional writes deduplicate matching event IDs and timestamps.

The vault uses the AWS Backup default encryption behavior. Explicit customer-managed KMS key configuration remains pending. The existing backup and history role inputs and notification topic must be supplied by the platform owner.

## Three recovery mechanisms

| Mechanism | Purpose |
| --- | --- |
| AWS Backup scheduled backups | Managed recovery points on a schedule, with lifecycle retention and optional regional copies |
| DynamoDB PITR | Continuous native recovery within the configured window, up to 35 days, with per-second selection |
| Data exports | DynamoDB exports table data from its PITR window to S3 for analytics, archival or migration |

Exports require PITR for DynamoDB export to S3. They produce data files and have their own storage and processing costs. This project does not create an export bucket or export job.

The application template already enables native PITR on TaskTable. Native PITR and AWS Backup scheduled recovery points are separate capabilities. Restores create a new table and require validation before any application cutover.

## Local verification

```powershell
python -m pytest backend/tests/test_backup_template.py
python -m pytest
python -m ruff check .
python -m mypy
```

The tests verify the PITR declaration, resource assignment, schedule, retention, event routing and history writer configuration. They do not verify live AWS state. After an explicitly approved deployment, verify PITR status and recovery windows on the actual table, successful backup jobs, notifications and any destination copy.

## Cost and operations

Backup storage, cross-Region transfer, restores and PITR can incur separate charges. A retained vault can continue to incur charges after stack deletion. Review retention and copy frequency before deployment. No AWS resources are created by the local tests.

[Amazon DynamoDB backup and restore](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Backup-and-Restore.html)

[AWS Backup for DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GettingStartedBackupsAWS.html)

[DynamoDB export to S3](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/S3DataExport.HowItWorks.html)