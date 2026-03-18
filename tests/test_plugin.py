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


def test_system_prompt_addition_mentions_markdown_link_syntax() -> None:
    """The addition must instruct Claude to use Markdown link syntax."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    # Must show both image-embed and plain-link syntax
    assert "![" in addition
    assert "](" in addition


def test_system_prompt_addition_shows_image_embed_example() -> None:
    """The addition must illustrate image-embed syntax with a concrete path example."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    # e.g. ![Wheel of Life](journals/media/...)
    assert "![" in addition
    assert "/" in addition


def test_system_prompt_addition_shows_file_link_example() -> None:
    """The addition must illustrate plain-link syntax for non-image files."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    # Should contain a plain [label](path) example (non-image)
    assert "[" in addition and "](" in addition
    assert ".md" in lower or "file" in lower


def test_system_prompt_addition_forbids_bare_backtick_paths() -> None:
    """The addition must explicitly warn against bare backtick code spans."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    assert "backtick" in lower or "code span" in lower


def test_system_prompt_addition_mentions_workspace_root() -> None:
    """The addition must reference the workspace root concept."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    assert "workspace root" in addition.lower()


def test_system_prompt_addition_forbids_absolute_paths() -> None:
    """The addition must tell Claude not to use absolute paths."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    assert "absolute" in lower or "leading slash" in lower or "/home" in lower


def test_system_prompt_addition_lists_image_suffixes() -> None:
    """The addition must enumerate supported image suffixes."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    # Core image types must be mentioned
    assert ".png" in addition
    assert ".jpg" in addition
    assert ".svg" in addition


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


def test_system_prompt_addition_bans_line_number_suffix() -> None:
    """The addition must explicitly prohibit :line_number suffixes in paths."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    assert "line" in lower and ("suffix" in lower or ":81" in lower or ":234" in lower)


def test_system_prompt_addition_bans_absolute_paths_everywhere() -> None:
    """The addition must ban absolute paths not just in links but everywhere in the reply."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    # Must convey a global ban, not just "use relative in links"
    assert "never" in addition.lower() or "must not" in addition.lower()
    assert "/home" in addition


def test_system_prompt_addition_covers_completion_summaries() -> None:
    """The addition must close the 'I just edited this file' loophole."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    # Should mention that summaries of performed work are also covered
    assert "updated" in lower or "created" in lower or "performed" in lower


def test_system_prompt_addition_bans_slash_in_backtick_span() -> None:
    """The addition must say that any path with a slash belongs in a Markdown link."""
    plugin = PykofinderPlugin()
    addition = plugin.get_system_prompt_addition()
    assert addition is not None
    lower = addition.lower()
    assert "slash" in lower or "contains a slash" in lower or "directory" in lower


def test_plugin_implements_base() -> None:
    """PykofinderPlugin must satisfy the PykoClawPlugin protocol via the base."""
    from pykoclaw.plugins import PykoClawPlugin

    plugin = PykofinderPlugin()
    assert isinstance(plugin, PykoClawPlugin)
