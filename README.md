# markdown-notes-mcp

A minimal [FastMCP](https://gofastmcp.com) server for personal markdown notes.
Each note is a single `.md` file (with front matter) inside a notes directory,
so you can also edit them with any text editor.

## Tools

| Tool | Description |
| --- | --- |
| `create_note(title, content, tags?, overwrite?)` | Create a note, or replace it with `overwrite=true`. |
| `read_note(title)` | Return a note's full markdown, including front matter. |
| `list_notes()` | List notes (newest first) with tags, dates, and word count. |
| `search_notes(query, limit?)` | Case-insensitive search over titles and bodies. |
| `delete_note(title)` | Delete a note by title. |

There is also a `notes://index` resource that renders all note titles as a
markdown list.

Titles are slugified into file names (`"MCP ideas"` → `mcp-ideas.md`). Titles
containing path separators or `..` are rejected, so notes can never be written
outside the notes directory.

## Setup

```sh
uv sync
```

## Run

```sh
uv run main.py
```

STDIO is the default transport. Notes are stored in `./notes`; override it with
the `NOTES_DIR` environment variable.

## Register with OpenCode

Add this to `opencode.json` (paths must be absolute):

```json
{
  "mcp": {
    "servers": {
      "markdown-notes-mcp": {
        "type": "local",
        "command": [
          "uv",
          "run",
          "/absolute/path/to/markdown-notes-mcp/main.py"
        ]
      }
    }
  }
}
```

or use it with any other MCP client that supports local stdio servers.

## Test

```sh
uv run pytest
```

The tests drive the real server in-process through `fastmcp.Client`, covering
the create → read → list → search → delete round trip, overwrite handling, and
path-traversal rejection.
