from pathlib import Path

from pykoclaw_pykofinder.index import WikilinkIndex
from pykoclaw.plugins import TransformContext
from pykoclaw_pykofinder.transform import make_pykofinder_url, transform_links


def test_make_pykofinder_url_encodes_path_and_fragment() -> None:
    path = Path("/tmp/My Note.md")
    url = make_pykofinder_url("http://example.test/w/", path, "Heading Here")
    assert url == "http://example.test/w/?path=%2Ftmp%2FMy%20Note.md#Heading%20Here"


def test_relative_markdown_link_rewritten(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See [Intro](pages/Introduction.md)"
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    expected_url = make_pykofinder_url(
        "http://example.test/w/", tmp_path / "pages" / "Introduction.md"
    )
    assert result == f"See [Intro]({expected_url})"


def test_http_markdown_link_left_untouched(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "See [site](https://example.com/page)"
    assert transform_links(text, "http://example.test/w/", tmp_path, index) == text


def test_markdown_image_rewritten(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    expected_url = make_pykofinder_url(
        "http://example.test/w/", tmp_path / "images" / "pic.png"
    )
    assert result == f"![alt]({expected_url})"


def test_wikilink_alias_and_heading(tmp_path: Path) -> None:
    note = tmp_path / "Note.md"
    note.write_text("# Note")
    index = WikilinkIndex(tmp_path)

    result = transform_links(
        "See [[Note#Intro|alias]]",
        "http://example.test/w/",
        tmp_path,
        index,
    )
    expected_url = make_pykofinder_url("http://example.test/w/", note, "Intro")
    assert result == f"See [alias]({expected_url})"


def test_unresolved_wikilink_left_unchanged(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "Missing [[Ghost Note]]"
    assert transform_links(text, "http://example.test/w/", tmp_path, index) == text


def test_embedded_image_wikilink_becomes_markdown_image(tmp_path: Path) -> None:
    image = tmp_path / "Note.png"
    image.write_bytes(b"png")
    index = WikilinkIndex(tmp_path)

    result = transform_links(
        "![[Note.png]]",
        "http://example.test/w/",
        tmp_path,
        index,
    )
    expected_url = make_pykofinder_url("http://example.test/w/", image)
    assert result == f"![Note.png]({expected_url})"


def test_native_image_extension_keeps_local_path(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    ctx = TransformContext(
        channel_prefix="wa",
        native_file_extensions=frozenset({".png"}),
    )
    result = transform_links(text, "http://example.test/w/", tmp_path, index, ctx)
    assert result == f"![alt]({tmp_path / 'images' / 'pic.png'})"


def test_non_native_image_extension_becomes_url(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = "![alt](images/pic.png)"
    ctx = TransformContext(channel_prefix="acp", native_file_extensions=frozenset())
    result = transform_links(text, "http://example.test/w/", tmp_path, index, ctx)
    expected_url = make_pykofinder_url(
        "http://example.test/w/", tmp_path / "images" / "pic.png"
    )
    assert result == f"![alt]({expected_url})"


# ---------------------------------------------------------------------------
# HTML <img> tag handling
# ---------------------------------------------------------------------------


def test_html_img_tag_rewritten_to_pykofinder_url(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/viz-act1.png" alt="Viz Act 1"/>'
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    expected_url = make_pykofinder_url(
        "http://example.test/w/",
        Path("/home/agent/my-knowledge/viz-act1.png"),
    )
    assert result == f"![Viz Act 1]({expected_url})"


def test_html_img_tag_native_extension_keeps_local_path(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/viz-full.png" alt="Viz Full"/>'
    ctx = TransformContext(
        channel_prefix="wa", native_file_extensions=frozenset({".png"})
    )
    result = transform_links(text, "http://example.test/w/", tmp_path, index, ctx)
    assert result == "![Viz Full](/home/agent/my-knowledge/viz-full.png)"


def test_html_img_self_closing_variant(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="/home/agent/my-knowledge/pic.jpg" alt="Label" />'
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    expected_url = make_pykofinder_url(
        "http://example.test/w/", Path("/home/agent/my-knowledge/pic.jpg")
    )
    assert result == f"![Label]({expected_url})"


def test_html_img_http_src_left_untouched(tmp_path: Path) -> None:
    index = WikilinkIndex(tmp_path)
    text = '<img src="https://example.com/remote.png" alt="Remote"/>'
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    assert result == text


def test_html_img_alt_order_agnostic(tmp_path: Path) -> None:
    """alt attribute before src should still work."""
    index = WikilinkIndex(tmp_path)
    text = '<img alt="My Image" src="/home/agent/my-knowledge/pic.png"/>'
    result = transform_links(text, "http://example.test/w/", tmp_path, index)
    expected_url = make_pykofinder_url(
        "http://example.test/w/", Path("/home/agent/my-knowledge/pic.png")
    )
    assert result == f"![My Image]({expected_url})"


# ---------------------------------------------------------------------------
# Paths with spaces (real filenames from my-knowledge worktree)
# ---------------------------------------------------------------------------

BASE = "http://finder.test/f/"
WORKSPACE = Path("/home/agent/my-knowledge")


def test_image_link_with_spaces_in_path(tmp_path: Path) -> None:
    """![desc](path with spaces.png) must be rewritten correctly."""
    index = WikilinkIndex(tmp_path)
    text = "![Wheel of Life](journals/media/2024-09-15 wheeloflife dot io.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE, tmp_path / "journals" / "media" / "2024-09-15 wheeloflife dot io.png"
    )
    assert result == f"![Wheel of Life]({expected_url})"


def test_plain_link_with_spaces_in_path(tmp_path: Path) -> None:
    """[label](path with spaces.md) must be rewritten correctly."""
    index = WikilinkIndex(tmp_path)
    text = (
        "[Notes](pages/Self-Development/2024-09-29 Discover Your Value Assessment.md)"
    )
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE,
        tmp_path
        / "pages"
        / "Self-Development"
        / "2024-09-29 Discover Your Value Assessment.md",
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
    )
    assert result == f"![Results]({expected_url})"


def test_root_level_image_link_rewritten(tmp_path: Path) -> None:
    """Image at workspace root (no subdirectory) must still be rewritten."""
    index = WikilinkIndex(tmp_path)
    text = "![Act III](viz-act1.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(BASE, tmp_path / "viz-act1.png")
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

    url1 = make_pykofinder_url(BASE, tmp_path / "viz-act1.png")
    url2 = make_pykofinder_url(BASE, tmp_path / "viz-full.png")
    url3 = make_pykofinder_url(
        BASE, tmp_path / "journals" / "media" / "2024-09-15 wheeloflife dot io.png"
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
    """[label](file.png) — plain link (no !) — must still be rewritten."""
    index = WikilinkIndex(tmp_path)
    text = "[View image](pages/charts/result.png)"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(
        BASE, tmp_path / "pages" / "charts" / "result.png"
    )
    assert result == f"[View image]({expected_url})"


def test_absolute_path_link_rewritten(tmp_path: Path) -> None:
    """An absolute path in a link (e.g. if Claude ignores the relative-path rule)
    must still be rewritten to a pykofinder URL."""
    index = WikilinkIndex(tmp_path)
    abs_path = "/home/agent/my-knowledge/viz-act1.png"
    text = f"![Act III]({abs_path})"
    result = transform_links(text, BASE, tmp_path, index)
    expected_url = make_pykofinder_url(BASE, Path(abs_path))
    assert result == f"![Act III]({expected_url})"


def test_already_http_link_untouched(tmp_path: Path) -> None:
    """Links that already have an http/https scheme must not be double-encoded."""
    index = WikilinkIndex(tmp_path)
    url = "http://finder.test/f/?path=%2Fsome%2Fpath.png"
    text = f"![Already done]({url})"
    result = transform_links(text, BASE, tmp_path, index)
    assert result == text
