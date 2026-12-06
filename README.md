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

The server runs over **Streamable HTTP** by default at
`http://127.0.0.1:8000/mcp`. Configure it with environment variables:

| Variable | Default | Description |
| --- | --- | --- |
| `MCP_TRANSPORT` | `http` | `http`, `streamable-http`, `sse`, or `stdio`. |
| `MCP_HOST` | `127.0.0.1` | Host/interface to bind to (`0.0.0.0` to expose on the network). |
| `MCP_PORT` | `8000` | Port to listen on. |
| `MCP_PATH` | `/mcp` | URL path of the MCP endpoint. |
| `NOTES_DIR` | `./notes` | Directory where notes are stored. |

For example:

```sh
MCP_HOST=0.0.0.0 MCP_PORT=9000 uv run main.py
```

To use the original stdio transport instead:

```sh
MCP_TRANSPORT=stdio uv run main.py
```

## Register with OpenCode

Start the server, then add it as a remote server:

```sh
opencode mcp add markdown-notes --url http://127.0.0.1:8000/mcp
```

Or add it to `opencode.json` manually:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "markdown-notes": {
        "type": "remote",
        "url": "http://127.0.0.1:8000/mcp"
      }
    }
  }
}
```

To keep using stdio instead (OpenCode launches the server itself):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "markdown-notes": {
        "type": "local",
        "command": [
          "uv",
          "run",
          "/absolute/path/to/markdown-notes-mcp/main.py"
        ],
        "environment": {
          "MCP_TRANSPORT": "stdio"
        }
      }
    }
  }
}
```

or use it with any other MCP client that supports Streamable HTTP or local
stdio servers.

## Test

```sh
uv run pytest
```

The tests drive the real server in-process through `fastmcp.Client`, covering
the create → read → list → search → delete round trip, overwrite handling, and
path-traversal rejection.
