import json
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[2]


def test_monitoring_template_resources() -> None:
    loader: Any = type("MonitoringLoader", (yaml.SafeLoader,), {})
    loader.add_multi_constructor("!", lambda instance, tag, node: instance.construct_scalar(node))
    with (ROOT / "monitoring/template.yaml").open(encoding="utf-8") as source:
        template = yaml.load(source, Loader=loader)
    resources = template["Resources"]
    alarms = [r for r in resources.values() if r["Type"] == "AWS::CloudWatch::Alarm"]
    assert len(alarms) == 5
    for alarm in alarms:
        assert alarm["Properties"]["Threshold"] in template["Parameters"]
        assert alarm["Properties"]["AlarmActions"] == ["NotificationTopicArn"]
    assert resources["RecoveryFailures"]["Properties"]["EventPattern"]["detail"]["status"] == [
        "FAILED",
        "TIMED_OUT",
        "ABORTED",
    ]
    restore = resources["RestoreFailures"]["Properties"]["EventPattern"]["detail"]
    assert restore["status"] == ["FAILED"]
    dashboard = resources["OperationsDashboard"]["Properties"]["DashboardBody"]
    assert len(json.loads(dashboard)["widgets"]) == 4
