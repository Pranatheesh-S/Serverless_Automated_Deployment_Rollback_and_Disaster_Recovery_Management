"""Render an isolated failure-test template locally. Never deploys."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render_failure(template: str) -> str:
    baseline_hash = hashlib.sha256(b"baseline").hexdigest()
    failure_hash = hashlib.sha256(b"failure").hexdigest()
    marker = f"AutoPublishCodeSha256: {baseline_hash}"
    condition = "!Equals [baseline, failure]"
    if template.count(marker) != 1 or template.count(condition) != 1:
        raise ValueError("Expected baseline template markers were not found")
    return template.replace(marker, f"AutoPublishCodeSha256: {failure_hash}").replace(
        condition, "!Equals [failure, failure]"
    )


def main() -> None:
    source = ROOT / "template-rollback-test.yaml"
    output = ROOT / "template-rollback-failure.generated.yaml"
    output.write_text(render_failure(source.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Created {output.name} locally")


if __name__ == "__main__":
    main()
