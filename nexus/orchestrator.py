from __future__ import annotations
import json
from typing import Any
from .gemini import GeminiClient
from .mcp_client import MCPClient


def gemini_tool_schema(mcp_tools: list[dict]) -> list[dict]:
    result = []
    for tool in mcp_tools:
        result.append({
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": tool.get("inputSchema", {"type": "object", "properties": {}})
        })
    return result


class NexusAgent:
    def __init__(self, gemini: GeminiClient, mcp: MCPClient):
        self.gemini = gemini
        self.mcp = mcp
        self.history: list[dict[str, Any]] = []
        self.tool_log: list[dict[str, Any]] = []

    def reply(self, user_text: str, approve_tools: bool = True) -> str:
        self.history.append({"role": "user", "content": user_text})
        tools = gemini_tool_schema(self.mcp.list_tools())
        for _ in range(5):
            response = self.gemini.generate(self.history, tools)
            if not response["function_calls"]:
                answer = response["text"] or "Gemini returned an empty text response."
                self.history.append({"role": "model", "content": answer})
                return answer

            # Execute only after explicit approval has been enabled by the UI.
            if not approve_tools:
                names = ", ".join(c["name"] for c in response["function_calls"])
                self.history.append({"role": "model", "content": f"I requested these tools: {names}. Tool execution is disabled."})
                return f"Tool execution is disabled. Requested tools: {names}"

            # Preserve Gemini's original functionCall parts in the conversation.
            self.history.append({"role": "model", "parts": response["parts"]})
            function_response_parts = []
            for call in response["function_calls"]:
                result = self.mcp.call_tool(call["name"], call["args"])
                is_error = result.get("isError", False)
                structured = result.get("structuredContent")
                if structured is None:
                    structured = result.get("content", [])
                self.tool_log.append({
                    "tool": call["name"], "arguments": call["args"],
                    "result": structured, "is_error": is_error
                })
                function_response_parts.append({
                    "functionResponse": {
                        "name": call["name"],
                        "response": {"result": structured, "isError": is_error}
                    }
                })
            self.history.append({"role": "user", "parts": function_response_parts})
        return "I reached the tool-call limit for this turn. Please narrow the request."

    def reset(self) -> None:
        self.history.clear()
        self.tool_log.clear()
