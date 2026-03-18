"""pykoclaw-pykofinder plugin package."""

from __future__ import annotations

from textwrap import dedent
from pathlib import Path

from pykoclaw.config import settings
from pykoclaw.plugins import PykoClawPluginBase, TransformContext

from pykoclaw_pykofinder.config import PykofinderSettings, get_config
from pykoclaw_pykofinder.index import WikilinkIndex
from pykoclaw_pykofinder.transform import transform_links


class PykofinderPlugin(PykoClawPluginBase):
    """Rewrite local file references to pykofinder viewer links."""

    def __init__(self) -> None:
        self._index: WikilinkIndex | None = None
        self._workspace_root: Path | None = None

    def get_config_class(self) -> type[PykofinderSettings] | None:
        return PykofinderSettings

    def get_system_prompt_addition(self) -> str | None:
        return dedent(
            """\
            When referencing any file from the workspace in your reply, always \
            format it as a Markdown link using the path relative to the workspace \
            root.  Use image-embed syntax for images, plain-link syntax for \
            everything else:

              Image:  ![Wheel of Life](journals/media/2024-09-15 wheeloflife dot io.png)
              File:   [Meeting Notes](documents/2024-Q1/meeting-notes.md)

            This applies to ALL file mentions in your reply — including summaries \
            of work you just performed ("I updated X", "I created Y").

            Rules:
            - Path inside a link MUST be relative to the workspace root — no \
              leading slash, no absolute path like /home/..., no :line_number suffix.
            - Include the full directory path, not just the filename.
            - Do NOT use bare backtick code spans for any path that contains a \
              slash. Use [label](relative/path.md) instead, whether you are \
              linking for navigation or reporting back what you just edited.
            - Absolute paths (/home/...) must NEVER appear in your reply — not \
              in links, not in code spans, not in plain text.
            - Never include a line-number suffix in a path (:81, :234, etc.); \
              these are editor/grep artifacts and have no place in a reply.
            - Image suffixes that require image-embed syntax: \
              .png .jpg .jpeg .gif .webp .svg .bmp .tiff
            - For headings use [Title](path/to/file.md#heading) or \
              [[File#Heading]] syntax.
            - A short bare filename with no directory component (e.g. `AGENTS.md`) \
              may be written in backticks only when naming it in passing, not \
              linking to it. Never include a slash or line number in a backtick span."""
        )

    def transform_response(self, text: str, ctx: TransformContext) -> str:
        config = get_config()
        if not config.base_url:
            return text

        workspace_root = settings.data
        if self._index is None or self._workspace_root != workspace_root:
            self._workspace_root = workspace_root
            self._index = WikilinkIndex(workspace_root)

        return transform_links(
            text,
            config.base_url,
            workspace_root,
            self._index,
            ctx,
            finder_root=config.finder_root,
        )


__all__ = ["PykofinderPlugin"]
