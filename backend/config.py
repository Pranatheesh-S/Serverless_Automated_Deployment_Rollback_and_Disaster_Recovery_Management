"""Local application configuration."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    primary_region: str
    recovery_region: str


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Read configuration without contacting AWS."""
    values = os.environ if environ is None else environ
    settings = Settings(
        app_name=values.get("APP_NAME", "serverless-dr-platform").strip(),
        app_env=values.get("APP_ENV", "local").strip(),
        primary_region=values.get("PRIMARY_REGION", "ap-south-1").strip(),
        recovery_region=values.get("RECOVERY_REGION", "ap-southeast-1").strip(),
    )
    if not all(
        (settings.app_name, settings.app_env, settings.primary_region, settings.recovery_region)
    ):
        raise ValueError("Configuration values must not be empty")
    if settings.primary_region == settings.recovery_region:
        raise ValueError("Primary and recovery regions must differ")
    return settings