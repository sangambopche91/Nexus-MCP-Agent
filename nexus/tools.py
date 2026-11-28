from __future__ import annotations

import ast
import datetime as dt
import math
import operator
import re
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from openpyxl import Workbook, load_workbook

BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE = BASE_DIR / "workspace"
WORKSPACE.mkdir(exist_ok=True)

_ALLOWED_BINOPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def current_time(timezone: str = "Asia/Kolkata") -> dict[str, str]:
    try:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo(timezone))
    except Exception as exc:
        raise ValueError(f"Unknown timezone: {timezone}") from exc
    return {"timezone": timezone, "datetime": now.isoformat(), "formatted": now.strftime("%Y-%m-%d %H:%M:%S %Z")}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        left, right = _safe_eval(node.left), _safe_eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 8:
            raise ValueError("Exponent is too large.")
        result = _ALLOWED_BINOPS[type(node.op)](left, right)
        if not math.isfinite(result) or abs(result) > 1e100:
            raise ValueError("Result is outside the supported range.")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Only basic arithmetic is allowed.")


def calculate(expression: str) -> dict[str, Any]:
    if len(expression) > 200:
        raise ValueError("Expression is too long.")
    tree = ast.parse(expression, mode="eval")
    result = _safe_eval(tree.body)
    return {"expression": expression, "result": result}


def _workspace_file(filename: str) -> Path:
    name = Path(filename).name
    if not name or name != filename or name in {".", ".."}:
        raise ValueError("Use a simple filename without directory paths.")
    path = (WORKSPACE / name).resolve()
    if path.parent != WORKSPACE.resolve():
        raise ValueError("File must stay inside workspace/.")
    return path


def excel_create(filename: str, sheet_name: str = "Sheet1", headers: list[str] | None = None) -> dict[str, Any]:
    if not filename.lower().endswith(".xlsx"):
        raise ValueError("Only .xlsx files are supported.")
    path = _workspace_file(filename)
    if path.exists():
        raise FileExistsError(f"{filename} already exists.")
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31] or "Sheet1"
    if headers:
        ws.append(headers)
    wb.save(path)
    return {"created": filename, "sheet": ws.title, "headers": headers or []}


def excel_read(filename: str, sheet_name: str | None = None, max_rows: int = 100) -> dict[str, Any]:
    path = _workspace_file(filename)
    if not path.exists():
        raise FileNotFoundError(filename)
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    rows = list(ws.iter_rows(values_only=True, max_row=max(1, min(int(max_rows), 500))))
    return {"filename": filename, "sheet": ws.title, "rows": [list(row) for row in rows]}


def excel_append(filename: str, values: list[Any], sheet_name: str | None = None) -> dict[str, Any]:
    path = _workspace_file(filename)
    if not path.exists():
        raise FileNotFoundError(filename)
    wb = load_workbook(path)
    ws = wb[sheet_name] if sheet_name else wb.active
    ws.append(values)
    wb.save(path)
    return {"filename": filename, "sheet": ws.title, "appended": values, "row": ws.max_row}


def sql_readonly(database: str, query: str, limit: int = 100) -> dict[str, Any]:
    if not re.match(r"^\s*select\b", query, flags=re.I):
        raise ValueError("Only SELECT queries are permitted.")
    if re.search(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum|replace)\b", query, flags=re.I):
        raise ValueError("Potentially mutating SQL is not permitted.")
    path = _workspace_file(database)
    if not path.exists():
        raise FileNotFoundError(database)
    limit = max(1, min(int(limit), 500))
    uri = f"file:{path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.set_authorizer(lambda action, arg1, arg2, db, trigger:
            sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION)
            else sqlite3.SQLITE_DENY)
        cur = conn.execute(query)
        rows = cur.fetchmany(limit)
        return {"columns": [d[0] for d in cur.description or []], "rows": [list(r) for r in rows], "row_count": len(rows)}
    finally:
        conn.close()


def fetch_webpage(url: str, max_chars: int = 8000) -> dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Only valid HTTP or HTTPS URLs are allowed.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")
    with httpx.Client(timeout=12, follow_redirects=True, headers={"User-Agent": "NexusMCPAgent/1.0"}) as client:
        response = client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text" not in content_type and "json" not in content_type and "xml" not in content_type:
            raise ValueError(f"Unsupported content type: {content_type}")
        text = response.text[:max(100, min(int(max_chars), 12000))]
    text = re.sub(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return {"url": str(response.url), "status_code": response.status_code, "text": text[:max_chars]}


TOOL_DEFINITIONS = [
    {"name": "current_time", "description": "Get the current date and time in an IANA timezone. Default Asia/Kolkata.",
     "inputSchema": {"type": "object", "properties": {"timezone": {"type": "string", "default": "Asia/Kolkata"}}, "required": []}},
    {"name": "calculate", "description": "Evaluate a basic arithmetic expression. Supports +, -, *, /, //, %, ** and parentheses.",
     "inputSchema": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}},
    {"name": "excel_create", "description": "Create a new Excel .xlsx workbook in workspace/.",
     "inputSchema": {"type": "object", "properties": {"filename": {"type": "string"}, "sheet_name": {"type": "string"}, "headers": {"type": "array", "items": {"type": "string"}}}, "required": ["filename"]}},
    {"name": "excel_read", "description": "Read rows from an Excel workbook in workspace/.",
     "inputSchema": {"type": "object", "properties": {"filename": {"type": "string"}, "sheet_name": {"type": "string"}, "max_rows": {"type": "integer"}}, "required": ["filename"]}},
    {"name": "excel_append", "description": "Append one row to an existing Excel workbook in workspace/.",
     "inputSchema": {"type": "object", "properties": {"filename": {"type": "string"}, "values": {"type": "array", "items": {"type": "string"}}, "sheet_name": {"type": "string"}}, "required": ["filename", "values"]}},
    {"name": "sql_readonly", "description": "Run a read-only SELECT query against a SQLite database file in workspace/.",
     "inputSchema": {"type": "object", "properties": {"database": {"type": "string"}, "query": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["database", "query"]}},
    {"name": "fetch_webpage", "description": "Fetch and extract readable text from a public HTTP/HTTPS webpage.",
     "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}, "max_chars": {"type": "integer"}}, "required": ["url"]}},
]

TOOL_FUNCTIONS = {
    "current_time": current_time, "calculate": calculate,
    "excel_create": excel_create, "excel_read": excel_read,
    "excel_append": excel_append, "sql_readonly": sql_readonly,
    "fetch_webpage": fetch_webpage,
}


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")
    return TOOL_FUNCTIONS[name](**arguments)

