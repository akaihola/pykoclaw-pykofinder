"""Configuration for the pykofinder link translation plugin."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class PykofinderSettings(BaseSettings):
    """Configuration for pykofinder response link rewriting."""

    base_url: str | None = None
    finder_root: Path | None = None
    """Filesystem path of the pykofinder ROOT directory (e.g. ``/home/agent/menu``).

    When set, the plugin resolves file links against the full pykofinder mount
    tree – including direct symlink children – so all links get canonical
    ``/f/<ROOT.name>/<symlink>/<rel>`` URLs instead of falling back to
    ``/f/?path=<abs>``.  Set via ``PYKOCLAW_PYKOFINDER_FINDER_ROOT``.
    """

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
