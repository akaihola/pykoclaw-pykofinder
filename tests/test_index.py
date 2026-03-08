from pathlib import Path

from pykoclaw_pykofinder.index import WikilinkIndex


def test_single_file_resolves(tmp_path: Path) -> None:
    note = tmp_path / "Note.md"
    note.write_text("# Note\n")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("Note") == note


def test_shortest_path_wins(tmp_path: Path) -> None:
    shallow = tmp_path / "Note.md"
    deep = tmp_path / "nested" / "Note.md"
    deep.parent.mkdir()
    shallow.write_text("shallow")
    deep.write_text("deep")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("Note") == shallow


def test_path_qualified_name_resolves(tmp_path: Path) -> None:
    a = tmp_path / "alpha" / "Note.md"
    b = tmp_path / "beta" / "Note.md"
    a.parent.mkdir()
    b.parent.mkdir()
    a.write_text("a")
    b.write_text("b")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("beta/Note") == b


def test_case_insensitive_match(tmp_path: Path) -> None:
    note = tmp_path / "Front Page.md"
    note.write_text("front")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("front page") == note


def test_hidden_directories_are_skipped(tmp_path: Path) -> None:
    hidden = tmp_path / ".obsidian" / "Note.md"
    hidden.parent.mkdir()
    hidden.write_text("hidden")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("Note") is None


def test_markdown_extension_preferred(tmp_path: Path) -> None:
    canvas = tmp_path / "Note.canvas"
    markdown = tmp_path / "Note.md"
    canvas.write_text("canvas")
    markdown.write_text("markdown")

    index = WikilinkIndex(tmp_path)
    assert index.resolve("Note") == markdown
    assert index.resolve("Note.canvas") == canvas
