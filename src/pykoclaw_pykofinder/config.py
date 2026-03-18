"""Configuration for the pykofinder link translation plugin."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    PydanticBaseSettingsSource,
)

# _build_env_files is intentionally imported from pykoclaw.config (single-underscore
# semi-public) so both packages share the identical .env resolution logic.
# See the docstring in pykoclaw.config._build_env_files for the full rationale.
from pykoclaw.config import _build_env_files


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
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            DotEnvSettingsSource(settings_cls, env_file=_build_env_files()),
            file_secret_settings,
        )


@lru_cache(maxsize=1)
def get_config() -> PykofinderSettings:
    """Return cached pykofinder plugin settings.

    The result is cached for the lifetime of the process.  ``PYKOCLAW_DATA``
    is read from the environment at first call; if it changes afterwards (e.g.
    in tests that set the env var after import), the cache will not reflect the
    new value.  Tests should instantiate ``PykofinderSettings()`` directly
    rather than calling ``get_config()``.
    """
    return PykofinderSettings()
