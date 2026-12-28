"""Check the local canary deployment template."""

from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[2]


def load_template() -> dict[str, Any]:
    loader: Any = type("TemplateLoader", (yaml.SafeLoader,), {})

    def construct(instance: Any, tag: str, node: Any) -> Any:
        if isinstance(node, yaml.SequenceNode):
            return instance.construct_sequence(node, deep=True)
        return instance.construct_scalar(node)

    loader.add_multi_constructor("!", construct)
    with (ROOT / "template.yaml").open(encoding="utf-8") as template:
        return yaml.load(template, Loader=loader)  # type: ignore[no-any-return]


def test_canary_alias_and_version_retention() -> None:
    resources = load_template()["Resources"]
    function = resources["TaskFunction"]["Properties"]
    assert function["AutoPublishAlias"] == "live"
    assert function["VersionDeletionPolicy"] == "Retain"
    deployment = function["DeploymentPreference"]
    assert deployment["Type"] == "Canary10Percent5Minutes"
    assert deployment["Alarms"] == ["TaskErrorAlarm", "ApiErrorAlarm"]
    assert deployment["Role"] == "CodeDeployRoleArn"


def test_alarm_and_notifications() -> None:
    resources = load_template()["Resources"]
    alarm = resources["TaskErrorAlarm"]["Properties"]
    assert alarm["MetricName"] == "Errors"
    assert alarm["TreatMissingData"] == "notBreaching"
    assert alarm["AlarmActions"] == ["DeploymentTopicArn"]
    triggers = resources["TaskFunction"]["Properties"]["DeploymentPreference"][
        "TriggerConfigurations"
    ]
    events_trigger = next(t for t in triggers if t["TriggerName"] == "TaskDeploymentEvents")
    assert "DeploymentRollback" in events_trigger["TriggerEvents"]
    assert events_trigger["TriggerTargetArn"] == "DeploymentTopicArn"
