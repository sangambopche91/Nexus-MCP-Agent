from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


class MCPClient:
    """Small synchronous stdio MCP client for this single local server."""
    def __init__(self, server_path: Path | None = None):
        self.server_path = server_path or Path(__file__).resolve().parent.parent / "mcp_server.py"
        self.process: subprocess.Popen | None = None
        self._next_id = 1

    def start(self) -> None:
        if self.process and self.process.poll() is None:
            return
        self.process = subprocess.Popen(
            [sys.executable, str(self.server_path)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1
        )
        result = self._request("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "nexus-mcp-agent", "version": "1.0.0"}
        })
        if result.get("protocolVersion") != "2024-11-05":
            self.close()
            raise RuntimeError("MCP server returned an unsupported protocol version.")
        self._notify("notifications/initialized", {})

    def _request(self, method: str, params: dict[str, Any]) -> dict:
        if not self.process or not self.process.stdin or not self.process.stdout:
            raise RuntimeError("MCP server is not running.")
        request_id = self._next_id
        self._next_id += 1
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        self.process.stdin.write(json.dumps(payload) + "\n")
        self.process.stdin.flush()
        while True:
            line = self.process.stdout.readline()
            if not line:
                raise RuntimeError("MCP server closed its output stream.")
            response = json.loads(line)
            if response.get("id") == request_id:
                if "error" in response:
                    raise RuntimeError(response["error"].get("message", "MCP request failed"))
                return response.get("result", {})

    def _notify(self, method: str, params: dict) -> None:
        if not self.process or not self.process.stdin:
            raise RuntimeError("MCP server is not running.")
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params}) + "\n")
        self.process.stdin.flush()

    def list_tools(self) -> list[dict]:
        self.start()
        return self._request("tools/list", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict) -> dict:
        self.start()
        return self._request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> None:
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except Exception:
                self.process.kill()
            self.process = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *_):
        self.close()
