import hashlib

import pytest

from scripts.build_metadata import build_metadata


def test_metadata_records_build_identity_and_digest() -> None:
    template = b"example"
    metadata = build_metadata("a" * 40, "1.2.3", "2026-01-01T00:00:00+00:00", template)
    assert metadata["commit_id"] == "a" * 40
    assert metadata["application_version"] == "1.2.3"
    assert metadata["build_timestamp"] == "2026-01-01T00:00:00+00:00"
    assert metadata["template_sha256"] == hashlib.sha256(template).hexdigest()


def test_metadata_rejects_missing_commit() -> None:
    with pytest.raises(ValueError, match="commit"):
        build_metadata("unknown", "1.0", "now", b"")