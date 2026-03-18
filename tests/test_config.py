"""Tests for PykofinderSettings configuration and .env file loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from pykoclaw_pykofinder.config import PykofinderSettings


class TestPykofinderSettingsDefaults:
    """Test PykofinderSettings default values."""

    def test_defaults_no_env_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test defaults when no .env file exists."""
        monkeypatch.chdir(tmp_path)
        # Redirect XDG_CONFIG_HOME to an empty temp dir so the real global
        # ~/.config/pykoclaw/.env does not bleed into the test.
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "empty-config"))

        s = PykofinderSettings()

        assert s.base_url is None
        assert s.finder_root is None

    def test_loads_from_cwd_env_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test loads PYKOCLAW_PYKOFINDER_BASE_URL from .env in CWD."""
        (tmp_path / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://example.test\n"
        )
        monkeypatch.chdir(tmp_path)

        s = PykofinderSettings()

        assert s.base_url == "https://example.test"

    def test_loads_from_xdg_config_env_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Global config is read from the XDG config directory."""
        config_home = tmp_path / "config-home"
        config_dir = config_home / "pykoclaw"
        config_dir.mkdir(parents=True)
        (config_dir / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://from-xdg-config\n"
        )

        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))

        s = PykofinderSettings()

        assert s.base_url == "https://from-xdg-config"

    def test_loads_from_pykoclaw_data_env_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A data-dir-local .env is loaded when PYKOCLAW_DATA points there."""
        data_dir = tmp_path / "workspace-data"
        data_dir.mkdir()
        (data_dir / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://from-data-dir\n"
        )

        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PYKOCLAW_DATA", str(data_dir))

        s = PykofinderSettings()

        assert s.base_url == "https://from-data-dir"

    def test_data_dir_env_file_overrides_global_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Per-data-dir config overrides the global XDG config file."""
        config_home = tmp_path / "config-home"
        (config_home / "pykoclaw").mkdir(parents=True)
        (config_home / "pykoclaw" / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://from-global-config\n"
        )

        data_dir = tmp_path / "workspace-data"
        data_dir.mkdir()
        (data_dir / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://from-data-dir\n"
        )

        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
        monkeypatch.setenv("PYKOCLAW_DATA", str(data_dir))

        s = PykofinderSettings()

        assert s.base_url == "https://from-data-dir"

    def test_env_var_overrides_env_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Env var PYKOCLAW_PYKOFINDER_BASE_URL overrides .env value."""
        (tmp_path / ".env").write_text(
            "PYKOCLAW_PYKOFINDER_BASE_URL=https://from-env-file\n"
        )
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PYKOCLAW_PYKOFINDER_BASE_URL", "https://from-env-var")

        s = PykofinderSettings()

        assert s.base_url == "https://from-env-var"
