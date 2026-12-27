# Architecture

## Application

The React dashboard will display deployment history, alarm status, backup jobs and recovery executions. Cognito will provide user sign-in. API Gateway will route requests to Python 3.12 Lambda handlers. DynamoDB will hold application records and recovery metadata. S3 will hold build artifacts and the static dashboard.

Separate application handlers from operational handlers so their responsibilities can evolve independently. The dashboard will submit recovery requests through the API and display approval state and validation evidence.

## Deployment

GitHub → CodePipeline → CodeBuild → S3 artifacts → CloudFormation/SAM → Lambda and CodeDeploy.

Build stages will run tests and produce versioned artifacts. SAM will publish Lambda versions and aliases. API Gateway will invoke the stable alias. CodeDeploy will shift a small share of traffic to the new version before promoting it. CloudWatch alarms will monitor errors during the shift. Configure CodeDeploy alarm monitoring and automatic rollback to return traffic to the last known good version if the deployment fails. Low traffic can leave alarms without enough samples, so the test plan must include representative traffic and missing-data behavior.

Deployment rollback changes application versions. It does not undo database writes or schema changes. Future releases should preserve compatibility with both versions during a canary.

## Backup

DynamoDB PITR provides a local recovery window in the primary Region. AWS Backup plans will create recovery points and copy eligible backups to a vault in the recovery Region. Track copy completion and age using events and job status. Cross-region copies are snapshots without PITR; their recovery point is the copy's source recovery point.

## Disaster recovery

The proposed recovery mode is pilot light with recovery infrastructure defined as code. EventBridge will deliver backup and operational events to handlers. A recovery request starts a Step Functions workflow in the recovery Region. The workflow selects a completed recovery point, checks its age, and requests a restore into a new table. It waits for completion, validates sample records and expected counts where available, then pauses for administrator approval. An approved execution may proceed to a separately authorized traffic cutover. Rejection, timeout or failed validation stops promotion and records the outcome. SNS will notify operators.

Recovery-region application infrastructure, identity configuration, artifacts and routing must be prepared and tested in a later approved phase. Recovery of data alone does not switch traffic. Define and measure recovery time and recovery point objectives during drills. Actual recovery point depends on successful copy cadence and lag.

## Boundaries

The primary and recovery Regions have separate regional resources and operational state. The browser communicates through the API; the workflow coordinates service operations and records decisions. See SECURITY.md for the intended ownership boundaries.
## AWS references

- [SAM gradual deployments](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)
- [DynamoDB cross-region backup copies](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/CrossRegionAccountCopyAWS.html)
- [AWS Backup continuous copy behavior](https://docs.aws.amazon.com/aws-backup/latest/devguide/point-in-time-recovery.html)
