import pytest

from backend.config import load_settings


def test_default_settings() -> None:
    settings = load_settings({})
    assert settings.app_env == "local"
    assert settings.primary_region == "ap-south-1"
    assert settings.recovery_region == "ap-southeast-1"


def test_environment_overrides() -> None:
    assert load_settings({"APP_NAME": "portfolio"}).app_name == "portfolio"


def test_regions_must_differ() -> None:
    with pytest.raises(ValueError, match="must differ"):
        load_settings({"RECOVERY_REGION": "ap-south-1"})


def test_empty_values_are_rejected() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        load_settings({"APP_ENV": " "})