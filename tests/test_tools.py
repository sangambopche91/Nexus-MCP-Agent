import pytest
from nexus import tools


def test_calculator_basic():
    assert tools.calculate("(12 + 8) * 2")["result"] == 40


def test_calculator_rejects_code():
    with pytest.raises(ValueError):
        tools.calculate("__import__('os').system('whoami')")


def test_calculator_rejects_large_exponent():
    with pytest.raises(ValueError):
        tools.calculate("2 ** 99")


def test_current_time():
    result = tools.current_time()
    assert result["timezone"] == "Asia/Kolkata"
    assert "datetime" in result


def test_excel_create_read_append(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    tools.excel_create("sample.xlsx", headers=["name", "score"])
    tools.excel_append("sample.xlsx", ["Asha", 95])
    result = tools.excel_read("sample.xlsx")
    assert result["rows"][0] == ["name", "score"]
    assert result["rows"][1] == ["Asha", 95]


def test_excel_rejects_path_traversal():
    with pytest.raises(ValueError):
        tools._workspace_file("../outside.xlsx")


def test_sqlite_read_only(tmp_path, monkeypatch):
    import sqlite3
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    db = tmp_path / "sample.db"
    con = sqlite3.connect(db)
    con.execute("create table people(name text)")
    con.execute("insert into people values ('Asha')")
    con.commit()
    con.close()
    result = tools.sql_readonly("sample.db", "SELECT name FROM people")
    assert result["rows"] == [["Asha"]]


def test_sql_rejects_mutation(tmp_path, monkeypatch):
    import sqlite3
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    db = tmp_path / "sample.db"
    sqlite3.connect(db).close()
    with pytest.raises(ValueError):
        tools.sql_readonly("sample.db", "DELETE FROM people")
