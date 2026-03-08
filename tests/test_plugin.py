"""Tests for PykofinderPlugin — protocol compliance and system prompt addition."""

from __future__ import annotations

from unittest.mock import patch

from pykoclaw_pykofinder import PykofinderPlugin


def test_system_prompt_addition_is_str() -> None:
    """get_system_prompt_addition() must return a non-empty string."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert isinstance(addition, str)
    assert len(addition) > 0


def test_system_prompt_addition_mentions_full_path() -> None:
    """The addition must explicitly instruct full paths, not partial ones."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    assert "full path" in lower


def test_system_prompt_addition_provides_good_example() -> None:
    """The addition must illustrate the correct format with a concrete example."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    # Should contain a backtick-formatted path example like `folder/file.md`
    assert "`" in addition
    assert "/" in addition


def test_system_prompt_addition_mentions_workspace_root() -> None:
    """The addition must reference the workspace root concept."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    assert "workspace root" in addition.lower()


def test_system_prompt_addition_always_returned_regardless_of_config() -> None:
    """The path-format instruction is returned even when base_url is not set.

    The instruction is about formatting, not about link generation — it must
    be injected unconditionally so the agent always uses the right style.
    """
    plugin = PykofinderPlugin()
    with patch(
        "pykoclaw_pykofinder.get_config",
        return_value=type("C", (), {"base_url": None})(),
    ):
        addition = plugin.get_system_prompt_addition()
    assert addition is not None and len(addition) > 0


def test_plugin_implements_base() -> None:
    """PykofinderPlugin must satisfy the PykoClawPlugin protocol via the base."""
    from pykoclaw.plugins import PykoClawPlugin

    plugin = PykofinderPlugin()
    assert isinstance(plugin, PykoClawPlugin)
