"""Filesystem-backed wikilink resolution for pykofinder links."""

from __future__ import annotations

from pathlib import Path


class WikilinkIndex:
    """Resolve Obsidian-style wikilinks inside a workspace tree."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root
        self._by_stem: dict[str, list[Path]] = {}
        self._all_files: list[Path] = []
        self._build()

    def _build(self) -> None:
        files: list[Path] = []
        for path in self.workspace_root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(self.workspace_root)
            if any(part.startswith(".") for part in rel.parts):
                continue
            files.append(rel)

        files.sort(key=lambda path: (len(path.parts), str(path).lower(), str(path)))
        self._all_files = files

        by_stem: dict[str, list[Path]] = {}
        for rel in files:
            by_stem.setdefault(rel.stem.lower(), []).append(rel)
        self._by_stem = by_stem

    def resolve(self, name: str, path_hint: str | None = None) -> Path | None:
        """Resolve a wikilink target name to an absolute file path."""
        del path_hint
        normalized = name.strip()
        if not normalized:
            return None

        requested = Path(normalized)
        explicit_extension = requested.suffix != ""

        if "/" in normalized:
            target = normalized.casefold()
            matches = [
                path
                for path in self._all_files
                if self._path_matches_target(path, target, explicit_extension)
            ]
            chosen = self._choose_match(
                matches,
                explicit_extension=explicit_extension,
                requested_suffix=requested.suffix.lower()
                if explicit_extension
                else None,
            )
            if chosen is None:
                return None
            return self.workspace_root / chosen

        matches = self._by_stem.get(requested.stem.lower(), [])
        chosen = self._choose_match(
            matches,
            explicit_extension=explicit_extension,
            requested_suffix=Path(normalized).suffix.lower()
            if explicit_extension
            else None,
        )
        if chosen is None:
            return None
        return self.workspace_root / chosen

    def _path_matches_target(
        self, path: Path, target: str, explicit_extension: bool
    ) -> bool:
        path_value = str(path).casefold()
        if explicit_extension:
            return path_value.endswith(target)
        return path_value.endswith(target) or path_value.endswith(f"{target}.md")

    def _choose_match(
        self,
        matches: list[Path],
        *,
        explicit_extension: bool,
        requested_suffix: str | None = None,
    ) -> Path | None:
        if explicit_extension:
            filtered = [
                path for path in matches if path.suffix.lower() == requested_suffix
            ]
            return filtered[0] if filtered else None

        markdown_matches = [path for path in matches if path.suffix.lower() == ".md"]
        if markdown_matches:
            return markdown_matches[0]
        return matches[0] if matches else None
