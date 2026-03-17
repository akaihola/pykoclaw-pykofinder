from pathlib import Path

from pykoclaw_pykofinder.index import WikilinkIndex
from pykoclaw.plugins import TransformContext
from pykoclaw_pykofinder.transform import (
    make_pykofinder_url,
    make_pykofinder_viewer_url,
    transform_links,
)


def test_backticked_markdown_link_moves_backticks_into_label_when_target_exists(
    tmp_path: Path,
) -> None:
    note = tmp_path / "pages" / "Introduction.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Intro")
    index = WikilinkIndex(tmp_path)
    text = "See `[Intro](pages/Introduction.md)`"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "See [`Intro`](pages/Introduction.md)"


def test_normalized_backticked_markdown_link_is_not_rewritten_to_pykofinder_url(
    tmp_path: Path,
) -> None:
    note = tmp_path / "pages" / "Introduction.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Intro")
    index = WikilinkIndex(tmp_path)
    text = "See [`Intro`](pages/Introduction.md)"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_backticked_markdown_link_left_unchanged_when_target_missing(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See `[Missing](pages/Missing.md)`"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_obsidian_link_left_untouched(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See [Rubric](obsidian://open?vault=my-knowledge&file=pages/IT/Memory%20Operating%20Rubric)"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_existing_md_filename_helper_backticks_filename() -> None:
    from pykoclaw_pykofinder.transform import _backtick_existing_md_filenames

    class StubIndex:
        _all_files = [Path("docs/AGENTS.md")]

    result = _backtick_existing_md_filenames(
        "Please check AGENTS.md before continuing.", StubIndex()
    )
    assert result == "Please check `AGENTS.md` before continuing."


def test_existing_md_filename_inside_link_label_not_backticked() -> None:
    from pykoclaw_pykofinder.transform import _backtick_existing_md_filenames

    class StubIndex:
        _all_files = [Path("docs/AGENTS.md")]

    text = "See [AGENTS.md](docs/AGENTS.md)"
    result = _backtick_existing_md_filenames(text, StubIndex())
    assert result == text


def test_existing_md_filename_inside_existing_backticks_not_changed() -> None:
    from pykoclaw_pykofinder.transform import _backtick_existing_md_filenames

    class StubIndex:
        _all_files = [Path("docs/AGENTS.md")]

    text = "Please check `AGENTS.md` before continuing."
    result = _backtick_existing_md_filenames(text, StubIndex())
    assert result == text


def test_existing_md_filename_is_backticked_when_followed_by_punctuation(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.md, then continue."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "Please check `AGENTS.md`, then continue."


def test_existing_md_filename_is_backticked_when_parenthesized(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check (AGENTS.md) before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "Please check (`AGENTS.md`) before continuing."


def test_existing_md_filename_is_backticked_when_sentence_ends_with_filename(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "The relevant file is AGENTS.md"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "The relevant file is `AGENTS.md`"


def test_existing_md_filename_is_backticked_when_at_start_of_sentence(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "AGENTS.md should be checked first."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "`AGENTS.md` should be checked first."


def test_existing_md_filename_is_backticked(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.md before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "Please check `AGENTS.md` before continuing."


def test_missing_md_filename_is_not_backticked(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.md before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_non_md_filename_is_not_backticked(tmp_path: Path) -> None:
    file = tmp_path / "docs" / "AGENTS.txt"
    file.parent.mkdir(parents=True)
    file.write_text("agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.txt before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_existing_md_filename_is_backticked(tmp_path: Path) -> None:
    note = tmp_path / "docs" / "AGENTS.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.md before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == "Please check `AGENTS.md` before continuing."


def test_missing_md_filename_is_not_backticked(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.md before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_non_md_filename_is_not_backticked(tmp_path: Path) -> None:
    file = tmp_path / "docs" / "AGENTS.txt"
    file.parent.mkdir(parents=True)
    file.write_text("agents")
    index = WikilinkIndex(tmp_path)
    text = "Please check AGENTS.txt before continuing."
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text

# ---------------------------------------------------------------------------
# Helpers – base_url is the pykofinder server root, without any /w/ suffix.
# ---------------------------------------------------------------------------

BASE = "http://finder.test"
BASE_F = "http://finder.test/f"  # alternate with a sub-prefix (no /w/)
BASE_C = "http://finder.test/coleaders"


def test_make_pykofinder_url_encodes_path_and_fragment(tmp_path: Path) -> None:
    workspace = tmp_path / "my-notes"
    workspace.mkdir()
    path = workspace / "My Note.md"
    url = make_pykofinder_url("http://example.test", path, workspace, "Heading Here")
    assert url == "http://example.test/w/my-notes/My%20Note.md#Heading%20Here"


def test_make_pykofinder_viewer_url_uses_canonical_workspace_path(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "my-notes"
    workspace.mkdir()
    path = workspace / "My Note.md"
    url = make_pykofinder_viewer_url(
        "http://example.test",
        path,
        workspace,
        "Heading Here",
    )
    assert url == "http://example.test/f/my-notes/My%20Note.md#Heading%20Here"


def test_make_pykofinder_url_path_outside_workspace(tmp_path: Path) -> None:
    """Absolute paths not under workspace_root fall back to stripped absolute path."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    outside = Path("/home/agent/other/pic.png")
    url = make_pykofinder_url("http://example.test", outside, workspace)
    assert url == "http://example.test/w/home/agent/other/pic.png"


def test_relative_markdown_link_rewritten(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See [Intro](pages/Introduction.md)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_viewer_url(
        BASE, tmp_path / "pages" / "Introduction.md", tmp_path
    )
    assert result == f"See [Intro]({expected_url})"


def test_http_markdown_link_left_untouched(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See [site](https://example.com/page)"
    assert transform_links(text, BASE, tmp_path, index) == text


def test_markdown_image_rewritten(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(BASE, tmp_path / "images" / "pic.png", tmp_path)
    assert result == f"![alt]({expected_url})"


def test_markdown_image_and_viewer_urls_use_workspace_path_format(
    tmp_path: Path,
) -> None:
    """Image embeds use /w/<workspace>/<relative>; plain links use /f/<workspace>/<relative>."""
    index = WikilinkIndex(tmp_path)
    ws_name = tmp_path.name

    img_result = transform_links("![alt](images/pic.png)", BASE, tmp_path, index)
    assert f"/w/{ws_name}/images/pic.png" in img_result
    assert "?path=" not in img_result

    link_result = transform_links("[doc](pages/note.md)", BASE, tmp_path, index)
    assert f"/f/{ws_name}/pages/note.md" in link_result
    assert "/f/?path=" not in link_result
    assert f"/w/{ws_name}/pages/note.md" not in link_result


def test_wikilink_alias_and_heading(tmp_path: Path) -> None:
    note = tmp_path / "Note.md"
    note.write_text("# Note")
    index = WikilinkIndex(tmp_path)

    result = transform_links(
        "See [[Note#Intro|alias]]",
        BASE,
        tmp_path,
        index,
    )
    expected_url = make_pykofinder_viewer_url(BASE, note, tmp_path, "Intro")
    assert result == f"See [alias]({expected_url})"


def test_unresolved_wikilink_left_unchanged(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "Missing [[Ghost Note]]"
    assert transform_links(text, BASE, tmp_path, index) == text


def test_embedded_image_wikilink_becomes_markdown_image(tmp_path: Path) -> None:
    image = tmp_path / "Note.png"
    image.write_bytes(b"png")
    index = WikilinkIndex(tmp_path)

    result = transform_links(
        "![[Note.png]]",
        BASE,
        tmp_path,
        index,
    )
    expected_url = make_pykofinder_url(BASE, image, tmp_path)
    assert result == f"![Note.png]({expected_url})"


def test_native_image_extension_keeps_local_path(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    ctx = TransformContext(
        channel_prefix="wa",
        native_file_extensions=frozenset({".png"}),
    )
    result = transform_links(text, BASE, tmp_path, index, ctx)
    assert result == f"![alt]({tmp_path / 'images' / 'pic.png'})"


def test_non_native_image_extension_becomes_url(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    ctx = TransformContext(channel_prefix="acp", native_file_extensions=frozenset())
    result = transform_links(text, BASE, tmp_path, index, ctx)
    expected_url = make_pykofinder_url(BASE, tmp_path / "images" / "pic.png", tmp_path)
    assert result == f"![alt]({expected_url})"


# ---------------------------------------------------------------------------
# HTML <img> tag handling
# ---------------------------------------------------------------------------


def test_html_img_tag_rewritten_to_pykofinder_url(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/viz-act1.png" alt="Viz Act 1"/>'
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE,
        Path("/home/agent/my-knowledge/viz-act1.png"),
        tmp_path,
    )
    assert result == f"![Viz Act 1]({expected_url})"


def test_html_img_tag_native_extension_keeps_local_path(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/viz-full.png" alt="Viz Full"/>'
    ctx = TransformContext(
        channel_prefix="wa", native_file_extensions=frozenset({".png"})
    )
    result = transform_links(text, BASE, tmp_path, index, ctx)
    assert result == "![Viz Full](/home/agent/my-knowledge/viz-full.png)"


def test_html_img_self_closing_variant(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/pic.jpg" alt="Label" />'
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE, Path("/home/agent/my-knowledge/pic.jpg"), tmp_path
    )
    assert result == f"![Label]({expected_url})"


def test_html_img_http_src_left_untouched(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="https://example.com/remote.png" alt="Remote"/>'
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_html_img_alt_order_agnostic(tmp_path: Path) -> None:
    """alt attribute before src should still work."""
    index = WikilinkIndex(tmp_path)
    text = '<img alt="My Image" src="/home/agent/my-knowledge/pic.png"/>'
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE, Path("/home/agent/my-knowledge/pic.png"), tmp_path
    )
    assert result == f"![My Image]({expected_url})"


# ---------------------------------------------------------------------------
# Paths with spaces (real filenames from my-knowledge worktree)
# ---------------------------------------------------------------------------

WORKSPACE = Path("/home/agent/my-knowledge")


def test_image_link_with_spaces_in_path(tmp_path: Path) -> None:
    """![desc](path with spaces.png) must be rewritten correctly."""
    index = WikilinkIndex(tmp_path)
    text = "![Wheel of Life](journals/media/2024-09-15 wheeloflife dot io.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE,
        tmp_path / "journals" / "media" / "2024-09-15 wheeloflife dot io.png",
        tmp_path,
    )
    assert result == f"![Wheel of Life]({expected_url})"


def test_plain_link_with_spaces_in_path(tmp_path: Path) -> None:
    """[label](path with spaces.md) must be rewritten correctly."""
    index = WikilinkIndex(tmp_path)
    text = (
        "[Notes](pages/Self-Development/2024-09-29 Discover Your Value Assessment.md)"
    )
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_viewer_url(
        BASE,
        tmp_path
        / "pages"
        / "Self-Development"
        / "2024-09-29 Discover Your Value Assessment.md",
        tmp_path,
    )
    assert result == f"[Notes]({expected_url})"


def test_svg_image_link_rewritten(tmp_path: Path) -> None:
    """SVG files must be treated as images and rewritten."""
    index = WikilinkIndex(tmp_path)
    text = (
        "![Results](pages/Self-Development/2024-09-15 wheeloflife dot io results.svg)"
    )
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE,
        tmp_path
        / "pages"
        / "Self-Development"
        / "2024-09-15 wheeloflife dot io results.svg",
        tmp_path,
    )
    assert result == f"![Results]({expected_url})"


def test_root_level_image_link_rewritten(tmp_path: Path) -> None:
    """Image at workspace root (no subdirectory) must still be rewritten."""
    index = WikilinkIndex(tmp_path)
    text = "![Act III](viz-act1.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(BASE, tmp_path / "viz-act1.png", tmp_path)
    assert result == f"![Act III]({expected_url})"


def test_multiple_links_in_one_response(tmp_path: Path) -> None:
    """All links in a multi-item response must be rewritten independently."""
    index = WikilinkIndex(tmp_path)
    text = (
        "**1. [Act III](viz-act1.png)**\n\n"
        "**2. [Full Story](viz-full.png)**\n\n"
        "**3. ![Wheel of Life](journals/media/2024-09-15 wheeloflife dot io.png)**"
    )
    result = transform_links(text, BASE, tmp_path, index)

    url1 = make_pykofinder_viewer_url(BASE, tmp_path / "viz-act1.png", tmp_path)
    url2 = make_pykofinder_viewer_url(BASE, tmp_path / "viz-full.png", tmp_path)
    url3 = make_pykofinder_url(
        BASE,
        tmp_path / "journals" / "media" / "2024-09-15 wheeloflife dot io.png",
        tmp_path,
    )
    assert url1 in result
    assert url2 in result
    assert url3 in result
    # None of the bare relative paths should appear outside a pykofinder URL.
    assert "(viz-act1.png)" not in result
    assert "(viz-full.png)" not in result


def test_non_image_link_with_image_extension_in_plain_link_syntax(
    tmp_path: Path,
) -> None:
    """[label](file.png) — plain link (no !) — must use /f/ viewer URL."""
    index = WikilinkIndex(tmp_path)
    text = "[View image](pages/charts/result.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_viewer_url(
        BASE, tmp_path / "pages" / "charts" / "result.png", tmp_path
    )
    assert result == f"[View image]({expected_url})"


def test_absolute_path_link_rewritten(tmp_path: Path) -> None:
    """An absolute path in a link (e.g. if Claude ignores the relative-path rule)
    must still be rewritten to a pykofinder URL."""
    index = WikilinkIndex(tmp_path)
    abs_path = "/home/agent/my-knowledge/viz-act1.png"
    text = f"![Act III]({abs_path})"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(BASE, Path(abs_path), tmp_path)
    assert result == f"![Act III]({expected_url})"


def test_already_http_link_untouched(tmp_path: Path) -> None:
    """Links that already have an http/https scheme must not be double-encoded."""
    index = WikilinkIndex(tmp_path)
    url = f"{BASE}/w/my-knowledge/some/path.png"
    text = f"![Already done]({url})"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text


def test_tilde_image_path_expanded_and_rewritten(tmp_path: Path) -> None:
    """Image links with a ~/... path must be tilde-expanded and rewritten to
    a pykofinder URL, not left as raw local paths that Slack cannot render.

    Regression: previously ``~/coleaders/docs/kuvat/kuva.png`` was treated as
    a relative path (``workspace_root / "~/coleaders/..."``), producing a
    broken URL.
    """
    from pathlib import Path as _Path

    index = WikilinkIndex(tmp_path)
    tilde_path = (
        "~/coleaders/docs/Yhteisöohjautuvuuden käsikirja/kuvat/kuva-01-sivu161.png"
    )
    text = f"![kuva-01-sivu161]({tilde_path})"
    result = transform_links(text, BASE, tmp_path, index)

    expected_abs = _Path(tilde_path).expanduser()
    expected_url = make_pykofinder_url(BASE, expected_abs, tmp_path)
    assert result == f"![kuva-01-sivu161]({expected_url})"
    # Must NOT contain a literal tilde in the URL.
    assert "~" not in result


def test_tilde_image_path_html_img_expanded_and_rewritten(tmp_path: Path) -> None:
    """<img src="~/..."> HTML image tags with tilde paths must also be expanded."""
    from pathlib import Path as _Path

    index = WikilinkIndex(tmp_path)
    tilde_path = "~/coleaders/docs/kuvat/kuva-01.png"
    text = f'<img src="{tilde_path}" alt="kuva"/>'
    result = transform_links(text, BASE, tmp_path, index)

    expected_abs = _Path(tilde_path).expanduser()
    expected_url = make_pykofinder_url(BASE, expected_abs, tmp_path)
    assert result == f"![kuva]({expected_url})"
    assert "~" not in result


def test_viewer_url_preserves_base_url_subpath(tmp_path: Path) -> None:
    workspace = tmp_path / "my-notes"
    workspace.mkdir()
    path = workspace / "Nested Note.md"
    url = make_pykofinder_viewer_url(BASE_F, path, workspace)
    assert url == "http://finder.test/f/f/my-notes/Nested%20Note.md"


def test_static_url_uses_workspace_mount_name(tmp_path: Path) -> None:
    workspace = tmp_path / "coleaders"
    workspace.mkdir()
    path = workspace / "docs" / "pic.png"
    url = make_pykofinder_url("http://finder.test", path, workspace)
    assert url == "http://finder.test/w/coleaders/docs/pic.png"


def test_make_url_with_finder_root_resolves_symlink_child(tmp_path: Path) -> None:
    """When finder_root is set, paths under symlinked children of finder_root
    resolve to /f/<finder_root.name>/<symlink_child>/<rel> instead of ?path=.

    Regression: absolute paths to files in, e.g., /home/agent/my-knowledge/
    fall outside workspace_root (/home/agent/.local/share/pykoclaw) and would
    previously hit the ?path= fallback even though pykofinder can serve them
    via the symlink mount /home/agent/menu/my-knowledge.
    """
    workspace_root = tmp_path / "pykoclaw-data"
    workspace_root.mkdir()
    actual = tmp_path / "workspace"
    docs = actual / "docs"
    docs.mkdir(parents=True)
    note = docs / "topic.md"
    note.write_text("# Topic")
    finder_root = tmp_path / "menu"
    finder_root.mkdir()
    (finder_root / "my-knowledge").symlink_to(actual, target_is_directory=True)

    from pykoclaw_pykofinder.transform import _make_url

    url = _make_url(
        BASE,
        "f",
        note.resolve(),
        workspace_root,
        finder_root=finder_root,
    )
    assert url == f"http://finder.test/f/menu/my-knowledge/docs/topic.md"
    assert "?path=" not in url


def test_make_url_with_finder_root_direct_containment(tmp_path: Path) -> None:
    """Paths directly under finder_root resolve to /f/<finder_root.name>/<rel>."""
    workspace_root = tmp_path / "pykoclaw-data"
    workspace_root.mkdir()
    finder_root = tmp_path / "menu"
    sub = finder_root / "docs"
    sub.mkdir(parents=True)
    note = sub / "readme.md"
    note.write_text("hi")

    from pykoclaw_pykofinder.transform import _make_url

    url = _make_url(BASE, "f", note, workspace_root, finder_root=finder_root)
    assert url == "http://finder.test/f/menu/docs/readme.md"
    assert "?path=" not in url


def test_transform_links_with_finder_root_avoids_query_path_fallback(
    tmp_path: Path,
) -> None:
    """transform_links accepts an optional finder_root and uses it for resolution."""
    workspace_root = tmp_path / "pykoclaw-data"
    workspace_root.mkdir()
    actual = tmp_path / "workspace"
    docs = actual / "docs"
    docs.mkdir(parents=True)
    (docs / "topic.md").write_text("# Topic")
    finder_root = tmp_path / "menu"
    finder_root.mkdir()
    (finder_root / "my-knowledge").symlink_to(actual, target_is_directory=True)

    index = WikilinkIndex(workspace_root)
    abs_path = docs / "topic.md"
    text = f"See [Topic]({abs_path})"
    result = transform_links(text, BASE, workspace_root, index, finder_root=finder_root)
    assert "?path=" not in result
    assert "/f/menu/my-knowledge/docs/topic.md" in result


def test_transform_links_with_direct_finder_root_uses_root_name(
    tmp_path: Path,
) -> None:
    """Direct containment under finder_root uses /f/<finder_root.name>/..., not an extra menu prefix."""
    workspace_root = tmp_path / "pykoclaw-data"
    workspace_root.mkdir()
    finder_root = tmp_path / "coleaders"
    docs = finder_root / "docs"
    docs.mkdir(parents=True)
    note = docs / "2026-03.md"
    note.write_text("# Uutiskatsaus")

    index = WikilinkIndex(workspace_root)
    text = f"See [Topic]({note})"
    result = transform_links(text, BASE, workspace_root, index, finder_root=finder_root)
    assert "/f/coleaders/docs/2026-03.md" in result
    assert "/f/menu/coleaders/" not in result
    assert "?path=" not in result


def test_transform_links_preserves_markdown_fragment_with_finder_root(
    tmp_path: Path,
) -> None:
    """Markdown links with #fragment keep the fragment outside the path encoding."""
    workspace_root = tmp_path / "coleaders"
    docs = workspace_root / "docs"
    docs.mkdir(parents=True)
    note = docs / "2026-03.md"
    note.write_text("# Uutiskatsaus")

    index = WikilinkIndex(workspace_root)
    text = "See [2026-03-09](docs/2026-03.md#2026-03-09)"
    result = transform_links(
        text, BASE, workspace_root, index, finder_root=workspace_root
    )
    assert "/f/coleaders/docs/2026-03.md#2026-03-09" in result
    assert "%23" not in result


def test_static_url_preserves_base_url_subpath(tmp_path: Path) -> None:
    workspace = tmp_path / "coleaders"
    workspace.mkdir()
    path = workspace / "docs" / "pic.png"
    url = make_pykofinder_url(BASE_C, path, workspace)
    assert url == "http://finder.test/coleaders/w/coleaders/docs/pic.png"


def test_plain_link_with_unicode_path_uses_canonical_workspace_path(
    tmp_path: Path,
) -> None:
    index = WikilinkIndex(tmp_path)
    path = tmp_path / "docs" / "Yhteisöohjautuvuuden käsikirja" / "luvut" / "osa-1"
    text = "[johdanto](docs/Yhteisöohjautuvuuden käsikirja/luvut/osa-1/00-johdanto.md)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_abs = path / "00-johdanto.md"
    expected_url = make_pykofinder_viewer_url(BASE, expected_abs, tmp_path)
    assert result == f"[johdanto]({expected_url})"
    assert f"/f/{tmp_path.name}/docs/" in result
    assert "/f/?path=" not in result
