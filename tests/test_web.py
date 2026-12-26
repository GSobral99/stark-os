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


@pytest.mark.parametrize(
    "text, expected",
    [
        ("search the web for the latest Python version", "the latest Python version"),
        ("Can you search online for ollama models?", "ollama models?"),
        ("Look up Tavily pricing online", "Tavily pricing"),
        ("find cheap GPUs on the web", "cheap GPUs"),
        ("web search: LangGraph checkpointer", "LangGraph checkpointer"),
        ("Pesquisa na web sobre o LangGraph", "o LangGraph"),
        ("procura online o preço do ollama", "o preço do ollama"),
        ("search the web", "search the web"),
        ("search the web for how to sell online", "how to sell online"),
        ("what does find on the web mean", "what does find on the web mean"),
    ],
)
def test_clean_query(text, expected):
    assert web.clean_query(text) == expected


def test_edith_web_request_skips_rag(monkeypatch):
    from agents import edith

    def no_rag(request):
        raise AssertionError("RAG must not run for web requests")

    monkeypatch.setattr(edith, "search", no_rag)
    monkeypatch.setattr(edith, "answer_from_web", lambda request, history, facts: "web answer")
    assert edith.run("search the web for Python") == "web answer"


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


@pytest.mark.parametrize(
    "text, expected",
    [
        ("the latest Python version", True),
        ("a última versão do Python", True),
        ("preço atual do ouro", True),
        ("what is electric current", False),
        ("history of Portugal", False),
        ("o último rei de Portugal", False),
    ],
)
def test_wants_recent(text, expected):
    assert web.wants_recent(text) is expected


def test_recent_query_filters_by_year(monkeypatch):
    calls = []
    fake_tavily(monkeypatch, [{"title": "T", "url": "http://a", "content": "c"}], calls)
    web.search("the latest Python version")
    assert [c.get("time_range") for c in calls] == ["year"]


def test_recent_query_retries_without_filter(monkeypatch):
    calls = []
    fake_tavily(monkeypatch, [], calls)
    web.search("the latest Python version")
    assert [c.get("time_range") for c in calls] == ["year", None]
    assert "2/" in web.usage_text()


def test_other_queries_are_not_filtered(monkeypatch):
    calls = []
    fake_tavily(monkeypatch, [], calls)
    web.search("history of Portugal")
    assert [c.get("time_range") for c in calls] == [None]


def test_excerpt_picks_the_matching_sentence():
    content = "# Intro\nThis guide helps you.\nWhat is the latest Python version?\nThe latest Python version is 3.14.3. Bye."
    assert web.excerpt(content, "the latest Python version") == "The latest Python version is 3.14.3."


def test_excerpt_is_short_clean_and_handles_empty():
    assert len(web.excerpt("python " * 200, "python")) <= web.MAX_EXCERPT + 3
    assert "\x1b" not in web.excerpt("python \x1b[31mred", "python")
    assert web.excerpt("", "python") == ""


def test_excerpts_stay_out_of_the_answer(monkeypatch):
    from agents import edith

    results = [{"title": "T", "url": "http://a.com/x", "content": "Python SECRET 3.15"}]
    reply = types.SimpleNamespace(message=types.SimpleNamespace(content="answer [1]"))
    monkeypatch.setattr(web, "search", lambda q: results)
    monkeypatch.setattr(edith.ollama, "chat", lambda **k: reply)
    answer = edith.run("search the web for python")
    assert "http://a.com/x" in answer and "SECRET" not in answer
    assert edith.take_excerpts() == [("http://a.com/x", "Python SECRET 3.15")]
    assert edith.take_excerpts() == []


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