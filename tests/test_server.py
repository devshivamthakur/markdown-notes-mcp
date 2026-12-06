import main
from fastmcp import Client


async def test_create_read_list_search_delete(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "NOTES_DIR", tmp_path)

    async with Client(main.mcp) as client:
        created = await client.call_tool(
            "create_note",
            {
                "title": "MCP ideas",
                "content": "Build a notes server.\n\nShip it.",
                "tags": ["mcp", "python"],
            },
        )
        assert created.data["ok"] is True
        assert created.data["path"] == "mcp-ideas.md"

        note = await client.call_tool("read_note", {"title": "MCP ideas"})
        assert "Build a notes server." in note.data
        assert "tags: mcp, python" in note.data

        listed = await client.call_tool("list_notes", {})
        assert [item["title"] for item in listed.data] == ["MCP ideas"]

        found = await client.call_tool("search_notes", {"query": "ship"})
        assert found.data[0]["title"] == "MCP ideas"
        assert "Ship it." in found.data[0]["matches"]

        deleted = await client.call_tool("delete_note", {"title": "MCP ideas"})
        assert deleted.data == {"ok": True, "deleted": "mcp-ideas.md"}

        empty = await client.call_tool("list_notes", {})
        assert empty.data == []


async def test_duplicate_requires_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "NOTES_DIR", tmp_path)

    async with Client(main.mcp) as client:
        await client.call_tool("create_note", {"title": "Recipe", "content": "v1"})

        duplicate = await client.call_tool(
            "create_note", {"title": "Recipe", "content": "v2"}, raise_on_error=False
        )
        assert duplicate.is_error

        replaced = await client.call_tool(
            "create_note",
            {"title": "Recipe", "content": "v2", "overwrite": True},
        )
        assert replaced.data["overwrote"] is True

        note = await client.call_tool("read_note", {"title": "Recipe"})
        assert note.data.endswith("v2\n")


async def test_title_cannot_escape_notes_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "NOTES_DIR", tmp_path)

    async with Client(main.mcp) as client:
        result = await client.call_tool(
            "create_note", {"title": "../escape", "content": "nope"}, raise_on_error=False
        )
        assert result.is_error
        assert not (tmp_path.parent / "escape.md").exists()
