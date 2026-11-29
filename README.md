# Nexus MCP Agent

A Gemini-powered AI assistant that discovers and executes external tools through the **Model Context Protocol (MCP)**.

Nexus MCP Agent connects Google's Gemini API with a local MCP server, enabling AI-powered interactions with tools such as calculators, Excel workbooks, SQLite databases, and webpage text retrieval.

The project demonstrates practical implementation of Agentic AI concepts, MCP communication, tool orchestration, and Python application development.

## Project Demonstration

Watch the complete working demonstration of Nexus MCP Agent:

[![Nexus MCP Agent Demo](docs/screenshots/main-interface.png)](https://youtu.be/qr9Lg48XoMM)

▶️ **[Watch Nexus MCP Agent Demo on YouTube](https://youtu.be/qr9Lg48XoMM)**

The demonstration covers:

- Gemini API integration and AI responses.
- MCP tool discovery and execution.
- Calculator tool execution.
- Tool execution history.
- Interactive Streamlit interface.
---

## Application Screenshots

### 1. Main Application Interface

![Nexus MCP Agent Main Interface](docs/screenshots/main-interface.png)

### 2. Gemini AI Chat

![Gemini AI Chat](docs/screenshots/gemini-chat.png)

### 3. MCP Tool Execution

![MCP Tool Execution](docs/screenshots/tool-execution.png)

### 4. MCP Execution History

![MCP Execution History](docs/screenshots/execution-history.png)

---

## Key Features

- **Gemini API Integration:** Uses Google's Gemini REST API for AI-powered responses.
- **MCP Server:** Implements a local MCP server using JSON-RPC 2.0 over standard input/output.
- **Dynamic Tool Discovery:** Discovers available tools using the MCP `tools/list` method.
- **Tool Execution:** Executes tools using the MCP `tools/call` method.
- **Calculator:** Performs restricted arithmetic calculations.
- **Excel Integration:** Reads and writes Excel workbooks.
- **SQLite Integration:** Executes read-only SQL queries.
- **Webpage Text Fetch:** Retrieves webpage text from HTTP/HTTPS URLs.
- **Current Time:** Provides current date and time.
- **Streamlit Interface:** Provides an interactive chat interface.
- **Execution History:** Displays tool execution activity and results.
- **Automated Testing:** Includes tests for tools and MCP protocol handling.

---

## System Architecture

The application follows a modular architecture in which the user interacts with the Streamlit interface, the agent communicates with Gemini, and the MCP client connects to the local MCP server to discover and execute tools.

```mermaid
flowchart TD
    A[User] --> B[Streamlit Chat Interface]
    B --> C[Agent Orchestrator]
    C <--> D[Google Gemini API]
    C --> E[MCP Client]
    E <-->|JSON-RPC 2.0 over stdio| F[Local MCP Server]
    F --> G[Calculator]
    F --> H[Current Time]
    F --> I[Excel Tools]
    F --> J[SQLite Read-only SQL]
    F --> K[Webpage Text Fetch]
    G --> F
    H --> F
    I --> F
    J --> F
    K --> F
    F --> E
    E --> C
    C --> B
```

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Google Gemini API | AI-powered responses |
| MCP | Standardized tool communication |
| JSON-RPC 2.0 | Request and response protocol |
| Streamlit | Interactive user interface |
| SQLite | Database operations |
| Pandas / OpenPyXL | Excel data handling |
| Pytest | Automated testing |
| Python-dotenv | Environment variable management |

---

## MCP Protocol and Tool Execution Workflow

Nexus uses the Model Context Protocol to connect the AI application with external tools.

### How it works

1. **Initialization:** The MCP client starts the local MCP server as a child process.
2. **Handshake:** The client and server perform the MCP initialization process.
3. **Tool Discovery:** The client sends `tools/list` to discover available tools.
4. **User Request:** The user enters a request through the Streamlit interface.
5. **AI Processing:** Gemini processes the request and determines whether a tool is needed.
6. **Tool Execution:** The application sends a `tools/call` request through the MCP client.
7. **Tool Response:** The MCP server executes the requested function and returns its result.
8. **Final Response:** The application presents the result through the chat interface.

### Communication

The MCP client and server communicate using newline-delimited JSON-RPC 2.0 messages over stdin/stdout.

The implementation includes:
- MCP initialization handshake.
- `notifications/initialized`.
- `tools/list`.
- `tools/call`.

Diagnostic messages are written to stderr to keep stdout protocol-clean.

---

## Available Tools

| Tool | Description |
|---|---|
| Calculator | Performs restricted arithmetic operations |
| Current Time | Returns current date and time |
| Excel Read | Reads Excel workbook data |
| Excel Append | Adds data to Excel workbooks |
| SQLite Query | Executes read-only SQL queries |
| Web Fetch | Retrieves text from webpages |

---

## Installation and Setup

### Requirements

- Python 3.11 or newer.
- Python 3.12 recommended.
- Google Gemini API key.
- Internet connection.

### Step 1: Clone the repository

```powershell
git clone https://github.com/sangambopche91/Nexus-MCP-Agent.git
cd Nexus-MCP-Agent
```

### Step 2: Create a virtual environment

```powershell
py -3.12 -m venv .venv
```

### Step 3: Activate the environment

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 5: Configure environment variables

Create your local `.env` file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

**Security:** Never upload your `.env` file or expose your API key on GitHub.

### Step 6: Run the application

```powershell
python -m streamlit run app.py
```

The application will open in your browser.

---

## Running Tests

Run the automated test suite:

```powershell
python -m pytest -q
```

The project previously passed 12 automated tests.

---

## Project Structure

```text
Nexus-MCP-Agent/
│
├── docs/
│   └── screenshots/
│       ├── main-interface.png
│       ├── gemini-chat.png
│       ├── tool-execution.png
│       └── execution-history.png
│
├── nexus/
│   ├── __init__.py
│   ├── gemini.py
│   ├── mcp_client.py
│   ├── orchestrator.py
│   └── tools.py
│
├── tests/
│   ├── test_tools.py
│   └── test_mcp_protocol.py
│
├── workspace/
│
├── app.py
├── mcp_server.py
├── .env.example
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Security and Limitations

Nexus includes several basic safety controls:

- SQL operations are restricted to read-only SELECT statements.
- Calculator expressions use a restricted arithmetic grammar.
- Web fetching supports HTTP/HTTPS URLs and limits response size.
- Excel writes are restricted to the project `workspace/` directory.
- API credentials are stored in environment variables.
- Tool execution can be enabled or disabled from the sidebar.

**Important:** This project is designed as a local demonstration and learning application. It is not a production-ready public service. Authentication, authorization, rate limiting, and additional deployment security controls are required before public deployment.

---

## Future Improvements

Potential improvements include:

- Support for additional MCP servers.
- More external tool integrations.
- Improved error handling and logging.
- Authentication and access control.
- Docker-based deployment.
- Cloud deployment support.

---

## License

This project is distributed under the license included in the repository.

---

## Attribution

This is an independent implementation. Any external repositories used as learning references should be acknowledged appropriately. Do not claim third-party code as original work.
