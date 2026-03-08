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
