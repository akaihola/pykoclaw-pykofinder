"""Configuration for the pykofinder link translation plugin."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class PykofinderSettings(BaseSettings):
    """Configuration for pykofinder response link rewriting."""

    base_url: str | None = None

    model_config = {
        "env_prefix": "PYKOCLAW_PYKOFINDER_",
        "env_file": (
            str(Path.home() / ".local" / "share" / "pykoclaw" / ".env"),
            ".env",
        ),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_config() -> PykofinderSettings:
    """Return cached pykofinder plugin settings."""
    return PykofinderSettings()
