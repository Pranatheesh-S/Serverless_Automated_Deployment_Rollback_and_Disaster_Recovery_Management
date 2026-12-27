"""Isolated test-only Lambda handler. No API Gateway route is defined."""
import json
import logging
import os
import time

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, object], context: object) -> dict[str, object]:
    enabled = (
        os.environ.get("ENVIRONMENT") == "rollback-test"
        and os.environ.get("FAILURE_SIMULATION_ENABLED") == "true"
    )
    logger.info(json.dumps({"event": "rollback_test_invocation", "failure_enabled": enabled}))
    if enabled:
        # Emit an embedded metric for the unhealthy response in this test stack only.
        print(json.dumps({
            "_aws": {
                "Timestamp": int(time.time() * 1000),
                "CloudWatchMetrics": [{
                    "Namespace": "RollbackSimulation",
                    "Dimensions": [["StackName"]],
                    "Metrics": [{"Name": "UnhealthyResponse", "Unit": "Count"}],
                }],
            },
            "StackName": os.environ.get("TEST_STACK", "local"),
            "UnhealthyResponse": 1,
        }))
        return {"statusCode": 503, "body": json.dumps({"status": "unhealthy"})}
    return {"statusCode": 200, "body": json.dumps({"status": "ok"})}