# Lambda canary and rollback

## Deployment behavior

The task stack uses SAM `AutoPublishAlias: live` and a CodeDeploy deployment preference. SAM generates numbered Lambda versions, the alias and the CodeDeploy application and deployment group. API events target the alias. The canary shifts 10% of traffic to the new version for five minutes, then shifts the remainder if the deployment remains healthy.

The first stack creation has no previous version to shift from. Gradual deployment applies to subsequent version updates. The template retains published versions. The existing pipeline still requires manual approval and deploys only to the development stack. The `live` alias identifies the serving version within each stack.

## Monitoring and notifications

The Lambda Errors alarm monitors the live alias. The API Gateway 5XXError alarm also covers application responses that return a server error without a Lambda invocation error. Either alarm can stop the deployment and initiate the SAM-managed rollback. Missing data is treated as nonbreaching, so a quiet canary can complete without meaningful traffic. Use representative requests during an approved deployment.

The existing SNS topic receives alarm and CodeDeploy success, failure and rollback events. Supply the topic and existing CodeDeploy role ARN as stack parameters. Delivery and service-role readiness have not been verified in AWS.

## Recovery

CodeDeploy restores traffic to the previous version when a configured deployment fails or an alarm stops it. CloudFormation manages the stack update and its rollback state. Review the deployment and stack status before retrying. Use the recorded commit, application version and build timestamp to identify the release. Retained Lambda versions and S3 artifacts support investigation and later releases.

Rollback changes the application version. It does not reverse DynamoDB writes. Keep old and new code compatible with the same records during a canary. Prefer additive fields and tolerate missing fields. Plan any data restoration separately.

## Local checks

```powershell
python -m pytest
python -m ruff check .
python -m mypy
sam validate --template-file template.yaml
```

The unit tests inspect local template settings. SAM validation requires the SAM CLI and may require configured AWS credentials. Actual traffic shifting, notifications and rollback require an explicitly approved cloud test.

[AWS SAM gradual deployments](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)