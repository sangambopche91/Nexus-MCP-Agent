from __future__ import annotations
import json
import os
from typing import Any
import httpx


class GeminiError(RuntimeError):
    pass


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if not self.api_key or self.api_key == "PASTE_YOUR_GEMINI_API_KEY_HERE":
            raise GeminiError("Gemini API key is missing. Add it to the .env file.")

    def generate(self, messages: list[dict[str, Any]], tools: list[dict] | None = None) -> dict:
        contents = []
        for item in messages:
            role = item.get("role", "user")
            if role == "assistant":
                role = "model"
            parts = item.get("parts")
            if parts is None:
                parts = [{"text": item.get("content", "")}]
            contents.append({"role": role, "parts": parts})

        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": (
                "You are Nexus, a careful AI assistant. Use available tools when they materially help. "
                "Never claim a tool ran unless a tool result is provided. Explain actions briefly."
            )}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048},
        }
        if tools:
            body["tools"] = [{"functionDeclarations": tools}]
            body["toolConfig"] = {"functionCallingConfig": {"mode": "AUTO"}}

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        try:
            response = httpx.post(url, params={"key": self.api_key}, json=body, timeout=60)
            if response.status_code >= 400:
                try:
                    detail = response.json().get("error", {}).get("message", response.text)
                except Exception:
                    detail = response.text
                raise GeminiError(f"Gemini API error ({response.status_code}): {detail}")
            data = response.json()
        except httpx.HTTPError as exc:
            raise GeminiError(f"Could not connect to Gemini: {exc}") from exc

        candidates = data.get("candidates", [])
        if not candidates:
            raise GeminiError("Gemini returned no response candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "\n".join(p.get("text", "") for p in parts if "text" in p).strip()
        calls = []
        for part in parts:
            if "functionCall" in part:
                fc = part["functionCall"]
                calls.append({"name": fc["name"], "args": fc.get("args", {})})
        return {"text": text, "function_calls": calls, "parts": parts, "raw": data}
