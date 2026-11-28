from mcp_server import handle


def test_initialize():
    response = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert response["result"]["protocolVersion"] == "2024-11-05"


def test_tools_list():
    response = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    names = [tool["name"] for tool in response["result"]["tools"]]
    assert "calculate" in names
    assert "excel_create" in names


def test_tool_call():
    response = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                       "params": {"name": "calculate", "arguments": {"expression": "5*5"}}})
    assert response["result"]["structuredContent"]["result"] == 25


def test_notification_has_no_response():
    assert handle({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) is None
