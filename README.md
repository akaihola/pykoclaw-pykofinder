# pykoclaw-pykofinder

Pykofinder response-transform plugin for pykoclaw.

It rewrites local workspace file references in agent replies so channels that
cannot open host-local paths receive clickable Pykofinder links instead.

## What it rewrites

- Markdown file links such as `[johdanto](docs/guide.md)`
- Markdown image embeds such as `![diagram](images/flow.png)`
- Obsidian wikilinks such as `[[Guide]]` and `![[image.png]]`
- HTML image tags such as `<img src="~/notes/pic.png" alt="pic"/>`

## URL behavior

The plugin emits two different Pykofinder URL forms:

- Plain file links use the viewer endpoint:
  `https://host/f/?path=%2Fabsolute%2Fpath%2Fto%2Ffile.md`
- Image/static embeds use the raw file endpoint:
  `https://host/w/<workspace-name>/path/to/image.png`

This split matters because the `/f/` endpoint expects the absolute filesystem
path in the `path` query parameter, while `/w/` serves static content from a
named mount path. The canonical mount name for workspace-local files is the
workspace root directory name.

Example:

```markdown
[johdanto](docs/Yhteisöohjautuvuuden käsikirja/luvut/osa-1/00-johdanto.md)
```

becomes:

```text
[johdanto](https://example.test/f/?path=%2Fhome%2Fagent%2Fcoleaders%2Fdocs%2FYhteis%C3%B6ohjautuvuuden%20k%C3%A4sikirja%2Fluvut%2Fosa-1%2F00-johdanto.md)
```

## Configuration

Set the Pykofinder server root URL:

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
