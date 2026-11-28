# Nexus MCP Agent

A Gemini-powered assistant that discovers and executes tools through the Model Context Protocol (MCP).

## Features
- Gemini API integration using Google's REST API (no OpenAI dependency).
- A local MCP server using JSON-RPC 2.0 over stdio.
- Dynamic MCP tool discovery (`tools/list`) and execution (`tools/call`).
- Built-in tools: current time, calculator, Excel workbook read/write, SQLite read-only SQL, and safe webpage text fetch.
- Streamlit chat interface with tool-call visibility and execution history.
- API key stored in `.env`; secrets are excluded from Git.
- Automated tests for core tools and MCP protocol handling.

## Requirements
- Python 3.11 or newer (Python 3.12 recommended).
- A Google Gemini API key.
- Internet access for Gemini and webpage fetch.

## Windows setup

1. Extract the ZIP.
2. Open PowerShell in the extracted `Nexus-MCP-Agent` folder.
3. Run:

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Open `.env` and paste your Gemini API key after `GEMINI_API_KEY=`.
5. Start the application:

```powershell
streamlit run app.py
```

## Run tests

```powershell
python -m pytest -q
```

## MCP protocol

The app launches `mcp_server.py` as a child process and communicates using newline-delimited JSON-RPC 2.0 messages on stdin/stdout. It implements the MCP initialization handshake, `notifications/initialized`, `tools/list`, and `tools/call`. Diagnostic output is written to stderr so stdout remains protocol-clean.

## Safety notes
- SQL tool accepts read-only SELECT statements only.
- Calculator evaluates a restricted arithmetic expression grammar.
- Web fetch only allows HTTP/HTTPS URLs and limits response size.
- Excel writes are restricted to the project `workspace/` directory.
- Tool execution can be enabled or disabled from the sidebar; executed calls and results are recorded in the execution history. Do not expose this app publicly without adding authentication and deployment hardening.

## Project structure

```text
Nexus-MCP-Agent/
├── app.py
├── mcp_server.py
├── nexus/
│   ├── __init__.py
│   ├── gemini.py
│   ├── mcp_client.py
│   ├── orchestrator.py
│   └── tools.py
├── tests/
│   ├── test_tools.py
│   └── test_mcp_protocol.py
├── workspace/
├── .env.example
├── .gitignore
├── requirements.txt
└── LICENSE
```

## Attribution
This is an independent implementation. If you used another repository as a learning reference, credit that repository in your own project history or acknowledgements rather than claiming its code as your original work.
