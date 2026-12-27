# Task infrastructure

The root `template.yaml` describes the task stack. It has not been deployed.

## Resources

| Logical resource | Purpose |
| --- | --- |
| TaskTable | DynamoDB table with a string `task_id` partition key. On-demand billing suits intermittent portfolio traffic. PITR is enabled. Retain policies preserve the table on stack deletion or replacement. |
| TaskLogGroup | CloudWatch log group for Lambda output. Retention defaults to 14 days and can be changed through the parameter. |
| TaskFunction | Python 3.12 Lambda handler. The table reference supplies `TASK_TABLE_NAME`. Logging points to the managed log group. |
| TaskApi | SAM REST API with stage `v1`. Function events associate the six routes with the handler. SAM generates the integration resources during transformation. |

The template accepts an existing execution role ARN through `LambdaExecutionRoleArn`. Role creation and permission review remain outside this template. The role must be reviewed by the platform owner before deployment. An explicit encryption key configuration has not been added. DynamoDB encrypts table data at rest by default.

## Parameters and outputs

`LogRetentionDays` accepts 7, 14, 30, 60 or 90. `ApiUrl` returns the stage URL and `TaskTableName` returns the generated table name after deployment. Resource names are generated where practical. The log group name uses the stack name to distinguish stacks.

## Validation

From the repository root in PowerShell, with the SAM CLI installed, run

```powershell
sam validate --template-file template.yaml
sam validate --lint --template-file template.yaml
```

SAM documentation notes that `sam validate` requires configured AWS credentials. The lint option adds template checks. Validation does not establish runtime behavior or authorize deployment. No deployment commands are part of this procedure.

[Validation reference](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-using-validate.html)