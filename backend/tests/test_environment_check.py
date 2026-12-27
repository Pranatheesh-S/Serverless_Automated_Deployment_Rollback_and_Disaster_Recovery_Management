from unittest.mock import patch

from scripts.check_aws_environment import check_command, check_region


def test_region_from_environment() -> None:
    assert check_region({"AWS_DEFAULT_REGION": "ap-south-1"}).ok
    assert not check_region({}).ok
    assert not check_region({"AWS_REGION": "us-east-1", "AWS_DEFAULT_REGION": "ap-south-1"}).ok


def test_missing_command() -> None:
    with patch("scripts.check_aws_environment.shutil.which", return_value=None):
        result = check_command("AWS CLI", ["aws", "--version"])
    assert not result.ok
    assert "PATH" in result.detail


def test_command_failure_does_not_display_output() -> None:
    with (
        patch("scripts.check_aws_environment.shutil.which", return_value="aws"),
        patch("scripts.check_aws_environment.subprocess.run") as run,
    ):
        run.return_value.returncode = 1
        run.return_value.stdout = "sensitive output"
        result = check_command("AWS CLI", ["aws", "--version"])
    assert not result.ok
    assert "sensitive" not in result.detail