"""Expose synthetic construction issues through a local MCP connection."""

import json
from pathlib import Path
import sys


ISSUE_URI = "demo://construction/issues.json"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "issues.json"
TOOL = {
    "name": "describe_fixture",
    "description": "Count the synthetic projects and issues.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    "annotations": {"readOnlyHint": True},
}


def handle(method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"resources": {}, "tools": {}},
            "serverInfo": {"name": "construction-fixture", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "resources/list":
        return {"resources": [{"uri": ISSUE_URI, "name": "issues.json", "mimeType": "application/json"}]}
    if method == "resources/read" and params.get("uri") == ISSUE_URI:
        return {"contents": [{"uri": ISSUE_URI, "mimeType": "application/json", "text": FIXTURE.read_text(encoding="utf-8")}]}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call" and params.get("name") == TOOL["name"] and not params.get("arguments"):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        counts = {key: len(fixture[key]) for key in ("projects", "issues")}
        return {"content": [{"type": "text", "text": json.dumps(counts)}], "structuredContent": counts}
    if method in {"resources/read", "tools/call"}:
        raise ValueError("Unknown fixture resource, tool, or arguments.")
    raise LookupError("Method does not exist.")


def respond(line):
    try:
        request = json.loads(line)
    except ValueError:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON."}}
    if not isinstance(request, dict) or not isinstance(request.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request."}}
    if "id" not in request:
        return None
    reply = {"jsonrpc": "2.0", "id": request["id"]}
    params = request.get("params", {})
    try:
        if not isinstance(params, dict):
            raise ValueError("Parameters must be an object.")
        reply["result"] = handle(request["method"], params)
    except ValueError as exc:
        reply["error"] = {"code": -32602, "message": str(exc)}
    except LookupError as exc:
        reply["error"] = {"code": -32601, "message": str(exc)}
    return reply


if __name__ == "__main__":
    for message in sys.stdin:
        response = respond(message)
        if response is not None:
            print(json.dumps(response), flush=True)
