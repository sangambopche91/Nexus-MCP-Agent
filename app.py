from __future__ import annotations
import json
import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

from nexus.gemini import GeminiClient, GeminiError
from nexus.mcp_client import MCPClient
from nexus.orchestrator import NexusAgent

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

st.set_page_config(page_title="Nexus MCP Agent", page_icon="🧠", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1100px; padding-top: 2rem;}
.hero {padding: 1.4rem 1.6rem; border: 1px solid rgba(128,128,128,.25); border-radius: 16px; margin-bottom: 1rem;}
.hero h1 {margin: 0 0 .25rem 0;}
.hero p {margin: 0; opacity: .72;}
[data-testid="stChatMessage"] {border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🧠 Nexus MCP Agent</h1><p>Gemini-powered assistant with dynamic MCP tool discovery and execution</p></div>', unsafe_allow_html=True)

if "agent" not in st.session_state:
    st.session_state.agent = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "mcp" not in st.session_state:
    st.session_state.mcp = MCPClient()

with st.sidebar:
    st.header("Control Panel")
    api_ready = bool(os.getenv("GEMINI_API_KEY")) and os.getenv("GEMINI_API_KEY") != "PASTE_YOUR_GEMINI_API_KEY_HERE"
    st.markdown("**Gemini API:** " + ("🟢 Key detected" if api_ready else "🔴 API key missing"))
    allow_tools = st.toggle("Allow tool execution", value=True, help="Turn off to prevent the agent from executing tools.")
    st.caption("Tool calls are visible in the execution log.")
    if st.button("New conversation", use_container_width=True):
        if st.session_state.agent:
            st.session_state.agent.reset()
        st.session_state.messages = []
        st.rerun()
    st.divider()
    st.subheader("Available MCP tools")
    try:
        available = st.session_state.mcp.list_tools()
        for tool in available:
            st.write("•", tool["name"])
    except Exception as exc:
        st.error(f"MCP server error: {exc}")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask Nexus to help with a task...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        try:
            if st.session_state.agent is None:
                gemini = GeminiClient()
                st.session_state.agent = NexusAgent(gemini, st.session_state.mcp)
            with st.spinner("Thinking..."):
                answer = st.session_state.agent.reply(prompt, approve_tools=allow_tools)
            st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
        except GeminiError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Unexpected error: {type(exc).__name__}: {exc}")

with st.expander("MCP execution history", expanded=False):
    agent = st.session_state.agent
    logs = agent.tool_log if agent else []
    if not logs:
        st.caption("No tools have been executed in this conversation.")
    else:
        for item in reversed(logs):
            st.markdown(f"**{item['tool']}** {'⚠️ Error' if item['is_error'] else '✅'}")
            st.code(json.dumps({"arguments": item["arguments"], "result": item["result"]}, indent=2, ensure_ascii=False), language="json")

st.caption("Nexus MCP Agent • Local MCP server • Gemini API")
