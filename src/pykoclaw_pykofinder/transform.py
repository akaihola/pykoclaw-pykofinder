"""Rewrite local markdown links and wikilinks to pykofinder URLs."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from urllib.parse import quote

from pykoclaw.plugins import TransformContext
from pykoclaw_pykofinder.index import WikilinkIndex

log = logging.getLogger(__name__)

WIKILINK_RE = re.compile(r"(!?)\[\[([^\]]+)\]\]")
MARKDOWN_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)]+)\)")

# Matches bare <img ...> or <img ... /> tags (HTML images emitted by Claude).
HTML_IMG_RE = re.compile(r"<img\b([^>]*?)/>|<img\b([^>]*?)>", re.IGNORECASE)
_SRC_ATTR_RE = re.compile(r'\bsrc="([^"]*)"', re.IGNORECASE)
_ALT_ATTR_RE = re.compile(r'\balt="([^"]*)"', re.IGNORECASE)

_SCHEME_PREFIXES = (
    "http://",
    "https://",
    "ftp://",
    "mailto:",
    "file://",
    "#",
    "data:",
)

_IMAGE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".bmp",
    ".tiff",
}


def _make_url(
    base_url: str,
    prefix: str,
    abs_path: Path,
    workspace_root: Path,
    fragment: str | None = None,
) -> str:
    """Build a pykofinder URL under *prefix* (``/w/`` or ``/f/``) for *abs_path*.

    ``/w/`` keeps using path-based URLs for raw/static file access via named
    mounts. Zone-1 files under the workspace root are exposed canonically as
    ``{base_url}/w/{workspace_root.name}/{relative_path}``.

    ``/f/`` uses the viewer endpoint contract expected by pykofinder:
    ``{base_url}/f/?path=<absolute-path>`` where the path query value is fully
    percent-encoded as one parameter value, not split into URL path segments.

    ``base_url`` must be the pykofinder server root (e.g.
    ``http://localhost:5001``), **without** a trailing slash or prefix.
    """
    base = base_url.rstrip("/")
    normalized_prefix = prefix.strip("/")

    if normalized_prefix == "f":
        encoded_abs_path = quote(str(abs_path), safe="")
        url = f"{base}/f/?path={encoded_abs_path}"
    else:
        try:
            rel = abs_path.relative_to(workspace_root)
            path_str = f"{workspace_root.name}/{rel}"
        except ValueError:
            # abs_path is outside workspace_root (e.g. an absolute path supplied
            # directly by the agent).  Strip the leading slash so the component
            # is still a valid URL path segment.
            path_str = str(abs_path).lstrip("/")

        encoded_path = quote(path_str, safe="/")
        url = f"{base}/{normalized_prefix}/{encoded_path}"
    if fragment:
        url = f"{url}#{quote(fragment, safe='')}"
    return url


def make_pykofinder_url(
    base_url: str, abs_path: Path, workspace_root: Path, fragment: str | None = None
) -> str:
    """Build a pykofinder ``/w/`` static-file URL for *abs_path*.

    Use this for image embeds (``![alt](url)``) where the raw file bytes are
    needed.  For plain hyperlinks use :func:`make_pykofinder_viewer_url`.
    """
    return _make_url(base_url, "w", abs_path, workspace_root, fragment)


def make_pykofinder_viewer_url(
    base_url: str, abs_path: Path, workspace_root: Path, fragment: str | None = None
) -> str:
    """Build a pykofinder ``/f/`` file-viewer URL for *abs_path*.

    Use this for plain hyperlinks (``[label](url)``) so clicking opens the
    pykofinder UI rather than serving raw bytes.
    """
    return _make_url(base_url, "f", abs_path, workspace_root, fragment)


def transform_links(
    text: str,
    base_url: str,
    workspace_root: Path,
    index: WikilinkIndex,
    ctx: TransformContext | None = None,
) -> str:
    ctx = ctx or TransformContext(
        channel_prefix="default", native_file_extensions=frozenset()
    )
    text = WIKILINK_RE.sub(
        lambda m: _replace_wikilink(m, base_url, workspace_root, index, ctx), text
    )
    # Normalise HTML <img src="local/path"> to markdown ![alt](url) before the
    # markdown pass so that Mitto's file-link post-processor never sees a raw
    # local path inside an HTML attribute (which it would corrupt).
    text = HTML_IMG_RE.sub(
        lambda m: _replace_html_img(m, base_url, workspace_root, ctx=ctx), text
    )
    text = MARKDOWN_IMAGE_RE.sub(
        lambda m: _replace_markdown_link(
            m, base_url, workspace_root, is_image=True, ctx=ctx
        ),
        text,
    )
    return MARKDOWN_LINK_RE.sub(
        lambda m: _replace_markdown_link(
            m, base_url, workspace_root, is_image=False, ctx=ctx
        ),
        text,
    )


def _replace_html_img(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    *,
    ctx: TransformContext,
) -> str:
    """Rewrite an HTML ``<img src="...">`` tag with a local path to ``![alt](url)``."""
    # Group 1: self-closing <img ... />, group 2: non-self-closing <img ...>
    attrs = match.group(1) or match.group(2)
    src_m = _SRC_ATTR_RE.search(attrs)
    if src_m is None:
        return match.group(0)  # no src attribute — leave untouched

    src = src_m.group(1).strip()
    if _has_scheme(src):
        return match.group(0)  # already an HTTP/data/… URL — leave untouched

    alt_m = _ALT_ATTR_RE.search(attrs)
    alt = alt_m.group(1) if alt_m else ""

    if src.startswith("~"):
        abs_path = Path(src).expanduser()
    elif src.startswith("/"):
        abs_path = Path(src)
    else:
        abs_path = workspace_root / src
    if abs_path.suffix.lower() not in _IMAGE_SUFFIXES:
        return match.group(0)  # not an image type we handle

    if ctx.supports_extension(abs_path.suffix):
        return f"![{alt}]({abs_path})"

    url = make_pykofinder_url(base_url, abs_path, workspace_root)
    return f"![{alt}]({url})"


def _replace_wikilink(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    index: WikilinkIndex,
    ctx: TransformContext,
) -> str:
    embed_marker, body = match.groups()
    target, heading, alias = _parse_wikilink_body(body)
    resolved = index.resolve(target)
    if resolved is None:
        log.warning("Unresolved wikilink: %s", target)
        return match.group(0)

    label = alias or Path(target).name or target
    is_image = embed_marker == "!" and resolved.suffix.lower() in _IMAGE_SUFFIXES
    if is_image and ctx.supports_extension(resolved.suffix):
        return f"![{label}]({resolved})"

    if is_image:
        url = make_pykofinder_url(base_url, resolved, workspace_root, heading)
        return f"![{label}]({url})"
    url = make_pykofinder_viewer_url(base_url, resolved, workspace_root, heading)
    return f"[{label}]({url})"


def _replace_markdown_link(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    *,
    is_image: bool,
    ctx: TransformContext,
) -> str:
    label, raw_target = match.groups()
    target = raw_target.strip()
    if _has_scheme(target):
        return match.group(0)

    if target.startswith("~"):
        abs_path = Path(target).expanduser()
    elif target.startswith("/"):
        abs_path = Path(target)
    else:
        abs_path = workspace_root / target
    if is_image and ctx.supports_extension(abs_path.suffix):
        return f"![{label}]({abs_path})"

    if is_image:
        url = make_pykofinder_url(base_url, abs_path, workspace_root)
        return f"![{label}]({url})"
    url = make_pykofinder_viewer_url(base_url, abs_path, workspace_root)
    return f"[{label}]({url})"


def _parse_wikilink_body(body: str) -> tuple[str, str | None, str | None]:
    alias: str | None = None
    heading: str | None = None
    target = body.strip()

    if "|" in target:
        target, alias = target.split("|", 1)
        target = target.strip()
        alias = alias.strip() or None

    if "#" in target:
        target, heading = target.split("#", 1)
        target = target.strip()
        heading = heading.strip() or None

    return target, heading, alias


def _has_scheme(target: str) -> bool:
    return target.lower().startswith(_SCHEME_PREFIXES)
