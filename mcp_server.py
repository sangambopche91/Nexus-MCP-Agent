"""Minimal MCP-compatible stdio server. stdout is reserved for JSON-RPC messages."""
from __future__ import annotations
import json
import sys
from nexus.tools import TOOL_DEFINITIONS, call_tool

PROTOCOL_VERSION = "2024-11-05"


def send(message: dict) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle(message: dict) -> dict | None:
    method = message.get("method")
    request_id = message.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "nexus-local-tools", "version": "1.0.0"}
        }}
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOL_DEFINITIONS}}
    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            result = call_tool(name, args)
            content = [{"type": "text", "text": json.dumps(result, ensure_ascii=False, default=str)}]
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": content, "isError": False, "structuredContent": result}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                "isError": True
            }}
    if request_id is not None:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return None


def main() -> None:
    for line in sys.stdin:
        try:
            message = json.loads(line)
            response = handle(message)
            if response is not None:
                send(response)
        except Exception as exc:
            print(f"MCP server error: {exc}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
