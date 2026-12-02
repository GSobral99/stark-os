import sys
import types

import pytest

from tools import web


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "USAGE_PATH", tmp_path / "usage.json")
    monkeypatch.setattr(web, "_session_count", 0)
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")


def fake_tavily(monkeypatch, results=None, calls=None):
    class InvalidAPIKeyError(Exception): ...
    class UsageLimitExceededError(Exception): ...

    class TavilyClient:
        def __init__(self, api_key):
            pass

        def search(self, **kwargs):
            if calls is not None:
                calls.append(kwargs)
            return {"results": results or []}

    mod = types.ModuleType("tavily")
    mod.TavilyClient = TavilyClient
    mod.InvalidAPIKeyError = InvalidAPIKeyError
    mod.UsageLimitExceededError = UsageLimitExceededError
    monkeypatch.setitem(sys.modules, "tavily", mod)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("search the web for the latest Python version", True),
        ("Look up Tavily pricing online", True),
        ("Pesquisa na web sobre o LangGraph", True),
        ("procura online o preço do ollama", True),
        ("what is the web?", False),
        ("find online.txt", False),
        ("read notes.txt", False),
        ("what is SQL injection?", False),
    ],
)
def test_wants_web(text, expected):
    assert web.wants_web(text) is expected


def test_missing_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY")
    monkeypatch.setattr(web, "load_dotenv", lambda: None)
    with pytest.raises(web.WebSearchError):
        web.search("x")


def test_search_uses_basic_depth_and_counts(monkeypatch):
    calls = []
    fake_tavily(monkeypatch, [{"title": "T", "url": "http://a", "content": "c" * 2000}], calls)
    results = web.search("python")
    assert calls[0]["search_depth"] == "basic"
    assert len(results[0]["content"]) == web.MAX_CHARS
    assert "1/" in web.usage_text()


def test_monthly_limit(monkeypatch):
    fake_tavily(monkeypatch)
    web._save_usage({"month": web._load_usage()["month"], "count": web.MONTHLY_LIMIT})
    with pytest.raises(web.WebSearchError):
        web.search("x")


def test_session_limit(monkeypatch):
    fake_tavily(monkeypatch)
    monkeypatch.setattr(web, "_session_count", web.SESSION_LIMIT)
    with pytest.raises(web.WebSearchError):
        web.search("x")