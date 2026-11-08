# pykoclaw-pykofinder

> This is a prototype developed using AI coding agents and not intended for production use.

Pykofinder response-transform plugin for pykoclaw.

It rewrites local workspace file references in agent replies so channels that
cannot open host-local paths receive clickable Pykofinder links instead.

The rewrite applies to **all** outgoing messages — both direct agent replies
and messages delivered from the `delivery_queue` (scheduled task results,
`send_*_message` MCP tool calls) — so links are always rewritten regardless
of whether a message originates from a live conversation or a background task.

## What it rewrites

- Markdown file links such as `[johdanto](docs/guide.md)`
- Markdown image embeds such as `![diagram](images/flow.png)`
- Obsidian wikilinks such as `[[Guide]]` and `![[image.png]]`
- HTML image tags such as `<img src="~/notes/pic.png" alt="pic"/>`

## URL behavior

The plugin emits two different Pykofinder URL forms:

- Workspace-local plain file links use the viewer endpoint:
  `https://host/f/<workspace-name>/path/to/file.md`
- Workspace-local image/static embeds use the raw file endpoint:
  `https://host/w/<workspace-name>/path/to/image.png`

For non-workspace document targets, the plugin keeps a legacy compatibility
fallback for the viewer endpoint:

- `https://host/f/?path=%2Fabsolute%2Fpath%2Fto%2Ffile.md`

`/w/` remains path-based only – the plugin does not emit a `/w/?path=` form.
The canonical mount name for workspace-local files is the workspace root
directory name.

Example:

```markdown
[johdanto](docs/Yhteisöohjautuvuuden käsikirja/luvut/osa-1/00-johdanto.md)
```

becomes:

```text
[johdanto](https://example.test/f/coleaders/docs/Yhteis%C3%B6ohjautuvuuden%20k%C3%A4sikirja/luvut/osa-1/00-johdanto.md)
```

## Configuration

Settings are loaded from the same `.env` files as `pykoclaw` (see pykoclaw README
for the full load order). The simplest way to configure globally:

```bash
# ~/.config/pykoclaw/.env
PYKOCLAW_PYKOFINDER_BASE_URL=https://example.test
PYKOCLAW_PYKOFINDER_FINDER_ROOT=/path/to/pykofinder/root
```

Or export as environment variables:

```bash
export PYKOCLAW_PYKOFINDER_BASE_URL=https://example.test
```

Use the server root only. Do not include `/f/` or `/w/` in the configured base
URL.

The plugin uses `PYKOCLAW_DATA` as the workspace root when resolving relative
paths.

## Native attachments

Channels that can upload files directly from disk can declare native file
extensions. For those channels, supported image paths stay as absolute local
paths instead of becoming Pykofinder URLs.

Channels without native attachment support receive HTTP URLs for both documents
and images.

## Testing

```bash
uv run --with pytest pytest tests/test_transform.py
```
