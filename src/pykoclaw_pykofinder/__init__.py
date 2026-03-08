"""pykoclaw-pykofinder plugin package."""

from __future__ import annotations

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

    def transform_response(self, text: str, ctx: TransformContext) -> str:
        config = get_config()
        if not config.base_url:
            return text

        workspace_root = settings.data
        if self._index is None or self._workspace_root != workspace_root:
            self._workspace_root = workspace_root
            self._index = WikilinkIndex(workspace_root)

        return transform_links(text, config.base_url, workspace_root, self._index, ctx)


__all__ = ["PykofinderPlugin"]
