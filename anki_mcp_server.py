"""AnkiConnect MCP Server — exposes Anki tools to Claude Desktop."""

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("anki")

ANKI_CONNECT_URL = "http://localhost:8765"


async def anki_request(action: str, **params) -> dict:
    """Send a request to AnkiConnect and return the result."""
    payload = {"action": action, "version": 6}
    if params:
        payload["params"] = params
    async with httpx.AsyncClient() as client:
        resp = await client.post(ANKI_CONNECT_URL, json=payload)
        resp.raise_for_status()
    data = resp.json()
    if data.get("error"):
        raise Exception(f"AnkiConnect error: {data['error']}")
    return data["result"]


@mcp.tool()
async def list_decks() -> list[str]:
    """List all deck names."""
    return await anki_request("deckNames")


@mcp.tool()
async def create_deck(name: str) -> int:
    """Create a new deck. Returns the deck ID."""
    return await anki_request("createDeck", deck=name)


@mcp.tool()
async def list_models() -> list[str]:
    """List all note type (model) names."""
    return await anki_request("modelNames")


@mcp.tool()
async def get_model_fields(model_name: str) -> list[str]:
    """Get the field names for a note type."""
    return await anki_request("modelFieldNames", modelName=model_name)


@mcp.tool()
async def add_note(
    deck: str,
    model: str,
    fields: dict[str, str],
    tags: list[str] | None = None,
) -> int:
    """Create a single flashcard. Returns the note ID.

    Args:
        deck: Deck name (created if it doesn't exist).
        model: Note type name (e.g. "Basic", "Cloze").
        fields: Field values keyed by field name (e.g. {"Front": "...", "Back": "..."}).
        tags: Optional list of tags.
    """
    note = {
        "deckName": deck,
        "modelName": model,
        "fields": fields,
        "options": {"allowDuplicate": False},
        "tags": tags or [],
    }
    return await anki_request("addNote", note=note)


@mcp.tool()
async def add_notes(
    deck: str,
    model: str,
    notes: list[dict],
    tags: list[str] | None = None,
) -> list[int | None]:
    """Batch create multiple flashcards. Returns a list of note IDs (null for failures).

    Args:
        deck: Deck name (created if it doesn't exist).
        model: Note type name.
        notes: List of dicts, each with a "fields" key (and optional "tags" key).
        tags: Optional default tags applied to all notes.
    """
    anki_notes = []
    for n in notes:
        anki_notes.append({
            "deckName": deck,
            "modelName": model,
            "fields": n["fields"],
            "options": {"allowDuplicate": False},
            "tags": n.get("tags", tags or []),
        })
    return await anki_request("addNotes", notes=anki_notes)


@mcp.tool()
async def find_notes(query: str) -> list[int]:
    """Search for notes using Anki query syntax. Returns a list of note IDs.

    Example queries: "deck:Default", "tag:marked", "front:hello".
    """
    return await anki_request("findNotes", query=query)


@mcp.tool()
async def get_notes_info(note_ids: list[int]) -> list[dict]:
    """Get detailed info for specific notes by their IDs."""
    return await anki_request("notesInfo", notes=note_ids)


@mcp.tool()
async def store_media(
    filename: str,
    path: str | None = None,
    data: str | None = None,
) -> str:
    """Store a media file in Anki's collection. Returns the filename.

    Provide either path (absolute file path) or data (base64-encoded content).
    Reference in card fields with <img src="filename"> or [sound:filename].

    Args:
        filename: Target filename in Anki's media folder.
        path: Absolute path to the source file.
        data: Base64-encoded file content (alternative to path).
    """
    if not path and not data:
        raise ValueError("Provide either 'path' or 'data'.")
    params = {"filename": filename}
    if path:
        params["path"] = path
    else:
        params["data"] = data
    return await anki_request("storeMediaFile", **params)


if __name__ == "__main__":
    mcp.run(transport="stdio")
