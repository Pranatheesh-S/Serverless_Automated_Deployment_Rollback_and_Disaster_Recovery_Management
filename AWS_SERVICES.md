# AWS service responsibilities

| Service | Planned role |
| --- | --- |
| Lambda | Run Python application and orchestration handlers |
| API Gateway | Expose dashboard and application APIs |
| DynamoDB | Store application and operation records; provide PITR |
| S3 | Store build artifacts and dashboard assets |
| CodePipeline | Coordinate source, build and deployment stages |
| CodeBuild | Run tests and package artifacts |
| CodeDeploy | Shift Lambda alias traffic and manage deployment rollback |
| CloudWatch | Collect logs and metrics; evaluate deployment alarms |
| EventBridge | Route backup and operational events |
| AWS Backup | Schedule backups and cross-region copies |
| Step Functions | Coordinate restore, validation and approval |
| SNS | Notify operators of workflow events |
| Cognito | Provide dashboard user authentication |
| KMS | Provide encryption keys where selected for data and artifacts |
| CloudTrail | Record AWS API activity for audit review |
| SAM | Describe serverless resources and deployment preferences |
| CloudFormation | Manage infrastructure stacks |
| GitHub | Host source and initiate pipeline changes |

All roles are proposed. No service has been provisioned.