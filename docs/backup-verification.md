# Backup verification and restore drill

## Read-only workflow

`template-backup-verification.yaml` defines a Standard Step Functions workflow and a Lambda verifier. It is a separate, undeployed stack. The workflow accepts a backup job ID in `backup_job_id` and uses the configured application table ARN.

The verifier reads the backup job and its recovery point. It checks job completion, matching resource and recovery point identifiers, an eligible recovery-point status and the remaining retention window. The default minimum remaining retention is seven days.

A metadata check cannot establish that a restore will succeed. The workflow returns `restore_tested: false`. Encryption policy is `NOT_EVALUATED` and overall policy status is `INCOMPLETE`. An operational pass moves the workflow to ReviewRequired. A failed operational check fails the execution. No restore is initiated.

The template references existing execution roles. Their readiness and live service behavior have not been verified.

## Local checks

```powershell
python -m pytest backend/tests/test_backup_verification.py
python -m pytest
python -m ruff check .
python -m mypy
```

Unit tests use mocked AWS responses. They do not contact AWS.

## Manual integration test plan

An actual restore creates a new table and incurs charges. Obtain explicit approval for the test, destination Region, cost and cleanup before proceeding.

1. Select a completed backup of the intended non-production source table. Confirm the recovery point and expected backup time.
2. In AWS Backup, select the recovery point and start a restore to a **new, uniquely named test DynamoDB table**. Confirm the destination name differs from the source and all existing tables.
3. Wait for the restore job to complete and the new table to become available. Record the restore job ID, source recovery point and elapsed time.
4. Compare the restored schema and representative records with the expected backup-time data. Check relevant indexes and application reads against the test table only. Counts can differ from the current source if writes occurred after backup.
5. Record the validation result and any differences. Keep production routing unchanged.
6. After the drill, obtain approval for cleanup of the specific test table. Confirm its name before deletion and record the outcome.

A successful drill provides evidence for that recovery point and test scenario. It does not establish that every future backup is recoverable.

[AWS Backup restore guide](https://docs.aws.amazon.com/aws-backup/latest/devguide/restoring-a-backup.html)