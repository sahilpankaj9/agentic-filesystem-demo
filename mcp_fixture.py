"""Serve synthetic context through a local MCP connection."""

import json
from pathlib import Path
import re
import sys
from typing import NamedTuple


SOURCE_DIR = Path(__file__).resolve().parent / "demo" / "workspace" / "sources"
URI_PREFIX = "demo://workspace/sources/"
PATH_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
MIME_TYPES = {".md": "text/markdown", ".txt": "text/plain"}
MAX_SOURCE_BYTES = 65_536
PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")

TOOL = {
    "name": "search_context",
    "description": "Find matching lines in the synthetic source files.",
    "inputSchema": {
        "type": "object",
        "required": ["query"],
        "additionalProperties": False,
        "properties": {
            "query": {
                "type": "string",
                "description": "Literal text to find, without case sensitivity.",
                "minLength": 1,
                "maxLength": 120,
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of lines to return.",
                "minimum": 1,
                "maximum": 20,
                "default": 8,
            },
        },
    },
    "annotations": {"readOnlyHint": True},
}


class Resource(NamedTuple):
    path: str
    mime_type: str
    content: str
    size: int


class ProtocolError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def load_catalog(source_dir: Path) -> dict[str, Resource]:
    if not source_dir.is_dir() or source_dir.resolve() != source_dir:
        raise ValueError("The source directory must be a regular directory in the checkout.")

    catalog = {}
    for path in sorted(source_dir.rglob("*")):
        relative = path.relative_to(source_dir)
        mime_type = MIME_TYPES.get(path.suffix)
        if not mime_type or not all(PATH_PART.fullmatch(part) for part in relative.parts):
            continue
        if not path.is_file() or path.resolve() != path:
            continue
        with path.open("rb") as source:
            content = source.read(MAX_SOURCE_BYTES + 1)
        if len(content) > MAX_SOURCE_BYTES:
            raise ValueError(f"Source file exceeds {MAX_SOURCE_BYTES} bytes: {relative}")
        name = relative.as_posix()
        catalog[URI_PREFIX + name] = Resource(name, mime_type, content.decode("utf-8"), len(content))
    if not catalog:
        raise ValueError("The source directory has no eligible text or Markdown files.")
    return catalog


def search_context(arguments: dict, catalog: dict[str, Resource]) -> list[dict]:
    if set(arguments) - {"query", "limit"}:
        raise ValueError("Only query and limit are valid arguments.")
    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip() or len(query) > 120 or not query.isprintable():
        raise ValueError("Query must contain 1 to 120 printable characters.")
    limit = arguments.get("limit", 8)
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Limit must be an integer from 1 to 20.")

    matches = []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    for uri, resource in catalog.items():
        for number, line in enumerate(resource.content.split("\n"), start=1):
            match = pattern.search(line)
            if match is None:
                continue
            start = max(0, match.start() - 60)
            matches.append({"path": resource.path, "uri": uri, "line": number, "text": line[start:start + 240]})
            if len(matches) == limit:
                return matches
    return matches


def handle(method: str, params: dict, catalog: dict[str, Resource]) -> dict:
    if method == "initialize":
        version = params.get("protocolVersion")
        if version not in PROTOCOL_VERSIONS:
            version = PROTOCOL_VERSIONS[0]
        return {
            "protocolVersion": version,
            "capabilities": {"resources": {}, "tools": {}},
            "serverInfo": {"name": "context-fixture", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "resources/list":
        return {
            "resources": [
                {"uri": uri, "name": resource.path, "mimeType": resource.mime_type, "size": resource.size}
                for uri, resource in catalog.items()
            ],
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str):
            raise ValueError("URI must be a string.")
        if uri not in catalog:
            raise ProtocolError(-32002, "Resource does not exist.")
        resource = catalog[uri]
        return {"contents": [{"uri": uri, "mimeType": resource.mime_type, "text": resource.content}]}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool.")
        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be an object.")
        result = {"matches": search_context(arguments, catalog)}
        return {"content": [{"type": "text", "text": json.dumps(result)}], "structuredContent": result}
    raise ProtocolError(-32601, "Method does not exist.")


def error_response(request_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def respond(line: str, catalog: dict[str, Resource]):
    try:
        request = json.loads(line)
    except ValueError:
        return error_response(None, -32700, "Invalid JSON.")
    if (
        not isinstance(request, dict)
        or request.get("jsonrpc") != "2.0"
        or not isinstance(request.get("method"), str)
    ):
        return error_response(None, -32600, "Invalid request.")
    if "id" not in request:
        return None
    request_id = request["id"]
    if type(request_id) not in (int, str):
        return error_response(None, -32600, "Request ID must be an integer or string.")
    params = request.get("params", {})
    try:
        if not isinstance(params, dict):
            raise ValueError("Parameters must be an object.")
        result = handle(request["method"], params, catalog)
    except ValueError as exc:
        return error_response(request_id, -32602, str(exc))
    except ProtocolError as exc:
        return error_response(request_id, exc.code, str(exc))
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def main() -> int:
    try:
        catalog = load_catalog(SOURCE_DIR)
    except (OSError, ValueError) as exc:
        print(f"Cannot load the source fixture: {exc}", file=sys.stderr)
        return 1
    for line in sys.stdin:
        response = respond(line, catalog)
        if response is not None:
            print(json.dumps(response), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
