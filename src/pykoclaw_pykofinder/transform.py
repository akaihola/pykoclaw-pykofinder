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
BACKTICKED_MARKDOWN_LINK_RE = re.compile(r"`\[([^\]]+)\]\(([^)]+)\)`")
EXISTING_MD_FILENAME_RE = re.compile(r"(?<![\w`/\[])([A-Za-z0-9][A-Za-z0-9_.-]*\.md)(?![\]\w(])")
PROTECTED_BACKTICKED_MARKDOWN_LINK = "ZZZPYKOFINDERBACKTICKEDLINK{i}ZZZ"
PROTECTED_UNCHANGED_BACKTICKED_MARKDOWN_LINK = "ZZZPYKOFINDERUNCHANGEDBACKTICKEDLINK{i}ZZZ"
PROTECTED_BACKTICKED_MD_FILENAME = "ZZZPYKOFINDERMDFILENAME{i}ZZZ"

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
    "obsidian://",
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


def _resolve_via_finder_root(abs_path: Path, finder_root: Path) -> str | None:
    """Return a ``<finder_root.name>/<rel>`` path string for *abs_path* if reachable.

    Checks direct containment under *finder_root* first, then resolves through each
    direct symlink child (bookmark mount), mirroring pykofinder's ``_mounted_path_parts``
    logic so the plugin generates the same canonical URLs as the server.

    Returns ``None`` when *abs_path* is not reachable via *finder_root*.
    """
    resolved_root = finder_root.resolve()
    mount_name = finder_root.name

    # 1. Direct containment (path is literally under finder_root or its resolved form)
    for base in (finder_root, resolved_root):
        try:
            rel = abs_path.relative_to(base)
            candidate = finder_root / rel
            if candidate.exists() and (
                candidate == abs_path or candidate.resolve() == abs_path.resolve()
            ):
                return f"{mount_name}/{rel}"
        except ValueError:
            pass

    # 2. Symlink child mounts (e.g. finder_root/my-knowledge → /home/agent/my-knowledge)
    try:
        for child in finder_root.iterdir():
            if not child.is_symlink():
                continue
            child_target = child.resolve()
            try:
                rel_from_child = abs_path.resolve().relative_to(child_target)
                return f"{mount_name}/{child.name}/{rel_from_child}"
            except ValueError:
                continue
    except PermissionError:
        pass

    return None


def _make_url(
    base_url: str,
    prefix: str,
    abs_path: Path,
    workspace_root: Path,
    fragment: str | None = None,
    finder_root: Path | None = None,
) -> str:
    """Build a pykofinder URL under *prefix* (``/w/`` or ``/f/``) for *abs_path*.

    When *finder_root* is provided (the pykofinder ROOT directory, e.g.
    ``/home/agent/menu``), paths are resolved against that tree first – including
    through direct symlink children (bookmark mounts) – producing canonical URLs
    like ``/f/menu/my-knowledge/docs/topic.md`` instead of the legacy
    ``/f/?path=<absolute-path>`` fallback.

    Without *finder_root*, workspace-local targets use path-based public URLs:

    - ``{base_url}/f/{workspace_root.name}/{relative_path}``
    - ``{base_url}/w/{workspace_root.name}/{relative_path}``

    For non-workspace targets, only viewer links keep the legacy compatibility
    fallback: ``{base_url}/f/?path=<absolute-path>``. Static ``/w/`` URLs never
    use ``?path=``.

    ``base_url`` must be the pykofinder server root (e.g.
    ``http://localhost:5001``), **without** a trailing slash or prefix.
    """
    base = base_url.rstrip("/")
    normalized_prefix = prefix.strip("/")

    if finder_root is not None:
        path_str = _resolve_via_finder_root(abs_path, finder_root)
        if path_str is not None:
            encoded_path = quote(path_str, safe="/")
            url = f"{base}/{normalized_prefix}/{encoded_path}"
            if fragment:
                url = f"{url}#{quote(fragment, safe='')}"
            return url

    try:
        rel = abs_path.relative_to(workspace_root)
        path_str = f"{workspace_root.name}/{rel}"
        encoded_path = quote(path_str, safe="/")
        url = f"{base}/{normalized_prefix}/{encoded_path}"
    except ValueError:
        if normalized_prefix == "f":
            encoded_abs_path = quote(str(abs_path), safe="")
            url = f"{base}/f/?path={encoded_abs_path}"
        else:
            encoded_path = quote(str(abs_path).lstrip("/"), safe="/")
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
    finder_root: Path | None = None,
) -> str:
    ctx = ctx or TransformContext(
        channel_prefix="default", native_file_extensions=frozenset()
    )
    text, normalized_backticked_links, unchanged_backticked_links = (
        _protect_backticked_markdown_links(text, workspace_root)
    )
    text = _backtick_existing_md_filenames(text, index)
    text = WIKILINK_RE.sub(
        lambda m: _replace_wikilink(
            m, base_url, workspace_root, index, ctx, finder_root=finder_root
        ),
        text,
    )
    # Normalise HTML <img src="local/path"> to markdown ![alt](url) before the
    # markdown pass so that Mitto's file-link post-processor never sees a raw
    # local path inside an HTML attribute (which it would corrupt).
    text = HTML_IMG_RE.sub(
        lambda m: _replace_html_img(
            m, base_url, workspace_root, ctx=ctx, finder_root=finder_root
        ),
        text,
    )
    text = MARKDOWN_IMAGE_RE.sub(
        lambda m: _replace_markdown_link(
            m, base_url, workspace_root, is_image=True, ctx=ctx, finder_root=finder_root
        ),
        text,
    )
    text = MARKDOWN_LINK_RE.sub(
        lambda m: _replace_markdown_link(
            m,
            base_url,
            workspace_root,
            is_image=False,
            ctx=ctx,
            finder_root=finder_root,
        ),
        text,
    )
    return _restore_protected_backticked_markdown_links(
        text, normalized_backticked_links, unchanged_backticked_links
    )


def _normalize_backticked_markdown_link(
    match: re.Match[str], workspace_root: Path
) -> str:
    label, raw_target = match.groups()
    target = raw_target.strip()
    if _has_scheme(target):
        return match.group(0)

    path_part, _, _fragment = target.partition("#")
    if path_part.startswith("~"):
        abs_path = Path(path_part).expanduser()
    elif path_part.startswith("/"):
        abs_path = Path(path_part)
    else:
        abs_path = workspace_root / path_part

    if abs_path.exists():
        return f"[`{label}`]({raw_target})"
    return match.group(0)



def _protect_backticked_markdown_links(
    text: str, workspace_root: Path
) -> tuple[str, list[str], list[str]]:
    normalized_links: list[str] = []
    unchanged_links: list[str] = []

    def replace(match: re.Match[str]) -> str:
        original = match.group(0)
        normalized = _normalize_backticked_markdown_link(match, workspace_root)
        if normalized == original:
            unchanged_links.append(original)
            return PROTECTED_UNCHANGED_BACKTICKED_MARKDOWN_LINK.format(
                i=len(unchanged_links) - 1
            )
        normalized_links.append(normalized)
        return PROTECTED_BACKTICKED_MARKDOWN_LINK.format(i=len(normalized_links) - 1)

    protected_text = BACKTICKED_MARKDOWN_LINK_RE.sub(replace, text)
    return protected_text, normalized_links, unchanged_links



def _restore_protected_backticked_markdown_links(
    text: str, normalized_links: list[str], unchanged_links: list[str]
) -> str:
    for i, value in enumerate(normalized_links):
        text = text.replace(PROTECTED_BACKTICKED_MARKDOWN_LINK.format(i=i), value)
    for i, value in enumerate(unchanged_links):
        text = text.replace(
            PROTECTED_UNCHANGED_BACKTICKED_MARKDOWN_LINK.format(i=i), value
        )
    return text



def _workspace_has_markdown_filename(index: WikilinkIndex, filename: str) -> bool:
    lower = filename.casefold()
    return any(
        path.name.casefold() == lower and path.suffix.lower() == ".md"
        for path in index._all_files
    )



def _protect_existing_md_filenames(text: str, index: WikilinkIndex) -> tuple[str, list[str]]:
    protected: list[str] = []

    def replace(match: re.Match[str]) -> str:
        filename = match.group(1)
        if not _workspace_has_markdown_filename(index, filename):
            return filename
        protected.append(f"`{filename}`")
        return PROTECTED_BACKTICKED_MD_FILENAME.format(i=len(protected) - 1)

    return EXISTING_MD_FILENAME_RE.sub(replace, text), protected



def _restore_protected_md_filenames(text: str, protected: list[str]) -> str:
    for i, value in enumerate(protected):
        text = text.replace(PROTECTED_BACKTICKED_MD_FILENAME.format(i=i), value)
    return text



def _backtick_existing_md_filenames(text: str, index: WikilinkIndex) -> str:
    protected_text, protected = _protect_existing_md_filenames(text, index)
    return _restore_protected_md_filenames(protected_text, protected)




def _replace_html_img(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    *,
    ctx: TransformContext,
    finder_root: Path | None = None,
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

    url = _make_url(base_url, "w", abs_path, workspace_root, finder_root=finder_root)
    return f"![{alt}]({url})"


def _replace_wikilink(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    index: WikilinkIndex,
    ctx: TransformContext,
    finder_root: Path | None = None,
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
        url = _make_url(
            base_url, "w", resolved, workspace_root, heading, finder_root=finder_root
        )
        return f"![{label}]({url})"
    url = _make_url(
        base_url, "f", resolved, workspace_root, heading, finder_root=finder_root
    )
    return f"[{label}]({url})"


def _replace_markdown_link(
    match: re.Match[str],
    base_url: str,
    workspace_root: Path,
    *,
    is_image: bool,
    ctx: TransformContext,
    finder_root: Path | None = None,
) -> str:
    label, raw_target = match.groups()
    # Already-normalised form [`label`](path) — leave untouched.
    if label.startswith("`") and label.endswith("`"):
        return match.group(0)
    target = raw_target.strip()
    if _has_scheme(target):
        return match.group(0)

    path_part, _, fragment = target.partition("#")
    fragment = fragment or None

    if path_part.startswith("~"):
        abs_path = Path(path_part).expanduser()
    elif path_part.startswith("/"):
        abs_path = Path(path_part)
    else:
        abs_path = workspace_root / path_part
    if is_image and ctx.supports_extension(abs_path.suffix):
        return f"![{label}]({abs_path})"

    if is_image:
        url = _make_url(
            base_url,
            "w",
            abs_path,
            workspace_root,
            fragment,
            finder_root=finder_root,
        )
        return f"![{label}]({url})"
    url = _make_url(
        base_url,
        "f",
        abs_path,
        workspace_root,
        fragment,
        finder_root=finder_root,
    )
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
