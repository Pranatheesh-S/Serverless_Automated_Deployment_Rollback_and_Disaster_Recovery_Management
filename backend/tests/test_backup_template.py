from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[2]


def load_template(name: str) -> dict[str, Any]:
    loader: Any = type("BackupLoader", (yaml.SafeLoader,), {})

    def construct(loader_instance: Any, tag: str, node: Any) -> Any:
        if isinstance(node, yaml.SequenceNode):
            return loader_instance.construct_sequence(node, deep=True)
        return loader_instance.construct_scalar(node)

    loader.add_multi_constructor("!", construct)
    with (ROOT / name).open(encoding="utf-8") as source:
        return yaml.load(source, Loader=loader)  # type: ignore[no-any-return]


def test_native_pitr_and_managed_backup_plan() -> None:
    app = load_template("template.yaml")
    assert (
        app["Resources"]["TaskTable"]["Properties"]["PointInTimeRecoverySpecification"][
            "PointInTimeRecoveryEnabled"
        ]
        is True
    )
    backup = load_template("template-backup.yaml")
    resources = backup["Resources"]
    rule = resources["TaskBackupPlan"]["Properties"]["BackupPlan"]["BackupPlanRule"][0]
    assert rule["ScheduleExpression"] == "BackupSchedule"
    assert rule["Lifecycle"]["DeleteAfterDays"] == "RetentionDays"
    selection = resources["TaskBackupSelection"]["Properties"]["BackupSelection"]
    assert selection["Resources"] == ["ApplicationTableArn"]
    assert resources["TaskBackupVault"]["Type"] == "AWS::Backup::BackupVault"


def test_backup_notifications_and_history() -> None:
    resources = load_template("template-backup.yaml")["Resources"]
    pattern = resources["BackupNotifications"]["Properties"]["EventPattern"]
    assert "COMPLETED" in pattern["detail"]["state"]
    assert "FAILED" in pattern["detail"]["state"]
    writer = resources["BackupHistoryWriter"]["Properties"]
    assert writer["Handler"] == "backend.handlers.history.ingest"
    assert writer["Environment"]["Variables"]["HISTORY_TABLE_NAME"] == "HistoryTableName"
