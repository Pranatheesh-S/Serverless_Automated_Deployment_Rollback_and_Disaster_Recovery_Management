# Centralized operational monitoring

## Layout

`monitoring/template.yaml` is a separate CloudFormation stack. It observes existing resources supplied as parameters. It does not create the application, backup plan or recovery workflow. The task stack already contains the Lambda error and API 5xx alarms used by CodeDeploy. Their thresholds are configurable through `LambdaErrorThreshold` and `ApiServerErrorThreshold`.

The monitoring stack adds a CloudWatch dashboard, five alarms and four EventBridge rules. Alarm actions and event targets use an existing SNS topic. The platform owner must confirm notification delivery before relying on it.

## Thresholds

| Signal | Default | Rationale |
| --- | --- | --- |
| Lambda errors | 1 in a minute | Fast canary feedback for a low-traffic portfolio app |
| API 5xx | 1 in a minute | Catch application server errors during a canary |
| Lambda duration | Maximum 2,500 ms for two minutes | Early warning of sustained slow requests |
| Lambda throttles | 1 per minute for two minutes | Indicates capacity pressure |
| API 4xx | 20 per minute for two minutes | Avoid paging for isolated invalid requests |
| DynamoDB read/write throttles | 1 per minute for two minutes | Detect repeated capacity pressure |

The first two alarms use one breaching datapoint across two periods. The others require two breaching datapoints in two periods. Missing data is nonbreaching. Adjust thresholds after observing normal traffic and latency. A quiet service can hide failures.

## Events and logs

The deployment rule forwards state changes for the specified CodeDeploy application and group. This includes rollback deployments. CodeDeploy's existing SNS trigger also sends rollback notifications, so duplicate messages are possible.

Backup and copy failure events match the supplied table ARN. Restore failure events match DynamoDB restores in the Region, including other tables. Recovery failures match the specified state machine ARN and include timeouts and aborted executions. EventBridge service events are best effort. The Step Functions execution event rule applies to Standard workflows.

The dashboard displays Lambda, API Gateway and DynamoDB metrics and a recent CloudWatch Logs query for the supplied task log group. Lambda logs use the retention configured in the task stack.

## Regional scope and cost

Use the application resource names and ARNs from the same Region as the monitoring stack. For recovery-region events, a separate monitoring stack can be planned in ap-southeast-1 once the recovery workflow exists. A single regional rule does not automatically receive events from another Region.

The five additional alarms and dashboard can incur recurring charges. Logs Insights queries incur charges based on data scanned when the log widget is viewed. Remove that widget if query cost is a concern. Event rules and SNS delivery may also incur charges. Review regional pricing before approval.

## Local validation

```powershell
python -m pytest
python -m ruff check .
python -m mypy
sam validate --template-file template.yaml
```

The separate monitoring template is plain CloudFormation. Its local structural tests run with pytest. AWS-side validation and delivery checks remain pending. No deployment is authorized by these instructions.

## References

- [CodeDeploy events](https://docs.aws.amazon.com/eventbridge/latest/ref/events-ref-codedeploy.html)
- [AWS Backup events](https://docs.aws.amazon.com/aws-backup/latest/devguide/eventbridge.html)
- [Step Functions events](https://docs.aws.amazon.com/eventbridge/latest/ref/events-ref-states.html)