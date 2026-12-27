# Controlled rollback simulation

## Isolation

`template-rollback-test.yaml` defines a separate test stack with no API Gateway route or function URL. The baseline returns 200. The generated failure revision returns 503 and emits a CloudWatch embedded metric under the test stack name. The failure switch requires the rollback-test environment and an explicit true value. The normal application does not use this handler.

## Local checks

```powershell
python -m scripts.render_rollback_test
python -m pytest
python -m ruff check .
python -m mypy
```

The renderer writes an ignored local failure template. It changes the literal version hash marker and condition so SAM can publish a new version on an update. It does not call AWS.

## Approved cloud exercise

No cloud exercise has been run. Obtain explicit approval for a dedicated test stack, its costs, and test invocation before creating or changing resources. Never use the production stack.

The planned exercise starts with the baseline stack, then updates that same test stack with the generated failure template. During the canary, controlled direct invocations of the test alias can reach the failure version. The emitted UnhealthyResponse metric should put the alarm into ALARM. CodeDeploy should stop the canary and roll back to the previous version. Confirm the deployment status, alias target and subsequent successful invocations of the previous version. Check SNS delivery for the deployment event.

## Expected evidence

The Lambda log contains `rollback_test_invocation` and its failure flag. Failure invocations emit the embedded metric and return an unhealthy response. Review the alarm transition, CodeDeploy rollback event and the executed Lambda version in the invocation logs. Metric ingestion and alarm evaluation can lag. Insufficient traffic can leave the canary untested.

## History

`scripts/rollback_history.py` records normalized deployment events to a local JSON history. Each event requires deployment_id, state, timestamp and version. The state machine validates transitions and handles a repeated final event. It is a local record utility, with no live CodeDeploy event consumer connected.

Local usage

```powershell
python -m scripts.rollback_history history.json event.json
```

Use a separate local history file for each exercise. The dashboard can later consume persisted deployment events. Cloud event ingestion and durable dashboard storage remain pending.

Rollback changes the Lambda version. It does not reverse database writes.