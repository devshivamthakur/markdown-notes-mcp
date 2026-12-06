"""A minimal MCP server for markdown notes.

Notes are stored as one `.md` file per note inside NOTES_DIR (default: ./notes).
Each file starts with a small YAML-style front matter block:

    ---
    title: Grocery list
    tags: home, errands
    created: 2026-12-06T10:00:00+00:00
    updated: 2026-12-06T10:00:00+00:00
    ---

Run with ``uv run main.py`` (HTTP transport, default http://127.0.0.1:8000/mcp).
Set ``MCP_TRANSPORT=stdio`` to use stdio instead.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP("markdown-notes-mcp", version="0.1.0")

NOTES_DIR = Path(
    os.environ.get("NOTES_DIR", Path(__file__).parent / "notes")
).expanduser()

FRONT_MATTER_DELIM = "---"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slugify(title: str) -> str:
    """Turn a note title into a safe file name (without extension)."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.strip().lower()).strip("-")
    if not slug:
        raise ValueError("Title must contain at least one letter or digit.")
    return slug


def _note_path(title: str) -> Path:
    """Resolve a title to a path inside NOTES_DIR, blocking traversal."""
    if "/" in title or "\\" in title or ".." in title:
        raise ValueError("Note titles cannot contain path separators or '..'.")
    notes_dir = NOTES_DIR.resolve()
    path = (notes_dir / f"{_slugify(title)}.md").resolve()
    if path.parent != notes_dir:
        raise ValueError("Note title must stay inside the notes directory.")
    return path


def _parse(text: str) -> tuple[dict[str, str], str]:
    """Split a note file into front matter metadata and body."""
    if not text.startswith(f"{FRONT_MATTER_DELIM}\n"):
        return {}, text
    end = text.find(f"\n{FRONT_MATTER_DELIM}\n", len(FRONT_MATTER_DELIM) + 1)
    if end == -1:
        return {}, text
    raw_meta = text[len(FRONT_MATTER_DELIM) + 1 : end]
    body = text[end + len(FRONT_MATTER_DELIM) + 2 :]
    meta: dict[str, str] = {}
    for line in raw_meta.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, body


def _render(title: str, content: str, tags: list[str], created: str, updated: str) -> str:
    return "\n".join(
        [
            FRONT_MATTER_DELIM,
            f"title: {title}",
            f"tags: {', '.join(tags)}",
            f"created: {created}",
            f"updated: {updated}",
            FRONT_MATTER_DELIM,
            "",
            content.rstrip() + "\n",
        ]
    )


def _summary(path: Path, text: str) -> dict[str, object]:
    meta, body = _parse(text)
    tags = [tag.strip() for tag in meta.get("tags", "").split(",") if tag.strip()]
    return {
        "title": meta.get("title") or path.stem,
        "tags": tags,
        "created": meta.get("created", ""),
        "updated": meta.get("updated", ""),
        "path": path.name,
        "words": len(body.split()),
    }


def _existing_notes() -> list[Path]:
    if not NOTES_DIR.exists():
        return []
    return sorted(NOTES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)


@mcp.tool
def create_note(
    title: str,
    content: str,
    tags: list[str] | None = None,
    overwrite: bool = False,
) -> dict[str, object]:
    """Create a markdown note (or replace it when ``overwrite`` is true)."""
    path = _note_path(title)
    existing = path.read_text(encoding="utf-8") if path.exists() else None
    if existing is not None and not overwrite:
        raise ValueError(f"Note '{title}' already exists. Set overwrite=true to replace it.")

    created = _parse(existing)[0].get("created", _now()) if existing else _now()
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(
        _render(title.strip(), content, tags or [], created, _now()),
        encoding="utf-8",
    )
    return {"ok": True, "path": path.name, "overwrote": existing is not None}


@mcp.tool
def read_note(title: str) -> str:
    """Return the full markdown content of a note, including front matter."""
    path = _note_path(title)
    if not path.exists():
        raise ValueError(f"Note '{title}' does not exist.")
    return path.read_text(encoding="utf-8")


@mcp.tool
def list_notes() -> list[dict[str, object]]:
    """List all notes, newest first."""
    return [_summary(path, path.read_text(encoding="utf-8")) for path in _existing_notes()]


@mcp.tool
def search_notes(query: str, limit: int = 10) -> list[dict[str, object]]:
    """Search note titles and contents for ``query`` (case-insensitive)."""
    needle = query.strip().lower()
    if not needle:
        raise ValueError("Query must not be empty.")
    if limit < 1:
        raise ValueError("limit must be at least 1.")

    results: list[dict[str, object]] = []
    for path in _existing_notes():
        text = path.read_text(encoding="utf-8")
        meta, body = _parse(text)
        title = meta.get("title") or path.stem
        matches = [
            line.strip()
            for line in body.splitlines()
            if needle in line.lower()
        ][:3]
        if needle in title.lower() or needle in body.lower():
            results.append(
                {
                    "title": title,
                    "path": path.name,
                    "matches": matches,
                }
            )
        if len(results) >= limit:
            break
    return results


@mcp.tool
def delete_note(title: str) -> dict[str, object]:
    """Delete a note by title."""
    path = _note_path(title)
    if not path.exists():
        raise ValueError(f"Note '{title}' does not exist.")
    path.unlink()
    return {"ok": True, "deleted": path.name}


@mcp.resource("notes://index")
def notes_index() -> str:
    """All note titles rendered as a markdown index."""
    notes = [_summary(path, path.read_text(encoding="utf-8")) for path in _existing_notes()]
    if not notes:
        return "_No notes yet._"
    return "\n".join(
        f"- **{note['title']}** (`{note['path']}`)"
        + (f" — tags: {', '.join(note['tags'])}" if note["tags"] else "")
        for note in notes
    )


if __name__ == "__main__":
    transport = os.environ.get("MCP_TRANSPORT", "http").lower()
    if transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(
            transport=transport,
            host=os.environ.get("MCP_HOST", "127.0.0.1"),
            port=int(os.environ.get("MCP_PORT", "8000")),
            path=os.environ.get("MCP_PATH", "/mcp"),
        )
