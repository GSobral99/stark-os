import io

from rich.console import Console

import ui


def capture(monkeypatch) -> io.StringIO:
    buf = io.StringIO()
    monkeypatch.setattr(ui, "console", Console(file=buf, width=100))
    return buf


def test_brackets_are_not_swallowed(monkeypatch):
    buf = capture(monkeypatch)
    ui.agent_panel("edith", "See [ar10_mensagens.pdf, p.32] for details")
    ui.agent_panel("ultron", "[tool] line 4: secret")
    out = buf.getvalue()
    assert "[ar10_mensagens.pdf, p.32]" in out
    assert "[tool]" in out


def test_tool_call_truncates_and_flattens(monkeypatch):
    buf = capture(monkeypatch)
    ui.tool_call("write_file", {"path": "a.txt", "content": "x" * 500}, "created\nok")
    out = buf.getvalue()
    assert "write_file" in out
    assert "x" * 100 not in out
    assert "created | ok" in out


def test_web_excerpts_are_plain_text(monkeypatch):
    buf = capture(monkeypatch)
    ui.web_excerpts([])
    assert buf.getvalue() == ""
    ui.web_excerpts([("https://a.com/x", "**bold** [red]x[/red]")])
    out = buf.getvalue()
    assert "[1] a.com" in out and "**bold** [red]x[/red]" in out


def test_route_line(monkeypatch):
    buf = capture(monkeypatch)
    ui.route_line("jarvis", "rule")
    assert "JARVIS" in buf.getvalue() and "rule" in buf.getvalue()

def test_tool_call_keeps_value_types(monkeypatch):
    buf = capture(monkeypatch)
    ui.tool_call("write_file", {"overwrite": False}, "ok")
    out = buf.getvalue()
    assert "overwrite=False" in out and "'False'" not in out