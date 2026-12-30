"""Load SmartCloud settings from environment variables and a local .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SmartCloudConfig:
    token: str
    user_id: str
    project_id: str
    region_id: str
    api_base: str


def load_env_file(path: Path = Path(".env")) -> None:
    """Load KEY=VALUE entries without printing or returning their values."""
    if not path.is_file():
        raise FileNotFoundError(f"Environment file not found: {path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_config() -> SmartCloudConfig:
    if Path(".env").is_file():
        load_env_file()
    values = {
        "api_base": os.environ.get("SMARTCLOUD_API_BASE"),
        "token": os.environ.get("SMARTCLOUD_TOKEN"),
        "user_id": os.environ.get("SMARTCLOUD_USER_ID"),
        "project_id": os.environ.get("SMARTCLOUD_PROJECT_ID"),
        "region_id": os.environ.get("SMARTCLOUD_REGION_ID"),
    }
    missing = [key for key, value in values.items() if not value]
    if missing:
        names = ", ".join(f"SMARTCLOUD_{name.upper()}" for name in missing)
        raise ValueError(f"Missing required environment variables: {names}")
    return SmartCloudConfig(**values)
