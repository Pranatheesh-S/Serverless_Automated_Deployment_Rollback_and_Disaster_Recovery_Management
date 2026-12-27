"""Validate local build outputs and write deployment metadata."""
import hashlib
import json
import os
import re
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path


def build_metadata(commit: str, version: str, timestamp: str, template: bytes) -> dict[str, str]:
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise ValueError("A full Git commit ID is required")
    if not version:
        raise ValueError("Application version is required")
    return {
        "commit_id": commit.lower(),
        "application_version": version,
        "build_timestamp": timestamp,
        "template_sha256": hashlib.sha256(template).hexdigest(),
    }


def main() -> None:
    template = Path("packaged.yaml").read_bytes()
    if b"TaskFunction" not in template or b"AWS::Serverless" not in template:
        raise ValueError("Packaged template is missing expected SAM resources")
    if not Path(".aws-sam/build/TaskFunction/backend/handlers/tasks.py").is_file():
        raise ValueError("Built Lambda handler is missing")
    if not Path("frontend/dist/index.html").is_file():
        raise ValueError("Frontend build output is missing")
    commit = os.environ.get("CODEBUILD_RESOLVED_SOURCE_VERSION")
    if not commit:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    with open("pyproject.toml", "rb") as project:
        version = tomllib.load(project)["project"]["version"]
    metadata = build_metadata(commit, version, datetime.now(UTC).isoformat(), template)
    Path("deployment-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    config = {"Parameters": {
        "LogRetentionDays": "14",
        "CommitId": metadata["commit_id"],
        "ApplicationVersion": metadata["application_version"],
        "BuildTimestamp": metadata["build_timestamp"],
    }}
    Path("pipelines/deployment-dev.json").write_text(json.dumps(config, indent=2) + "\n")


if __name__ == "__main__":
    main()