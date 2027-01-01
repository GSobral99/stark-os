import types

import pytest

from agents import edith


def part(text):
    return types.SimpleNamespace(message=types.SimpleNamespace(content=text))


@pytest.fixture(autouse=True)
def no_docs(monkeypatch):
    monkeypatch.setattr(edith, "search", lambda q: [])


def test_text_arrives_in_steps(monkeypatch):
    monkeypatch.setattr(edith.ollama, "chat", lambda **k: iter([part("Hel"), part("lo"), part("")]))
    seen = []
    assert edith.run("hi", on_text=seen.append) == "Hello"
    assert seen == ["Hel", "Hello"]


def test_works_without_callback(monkeypatch):
    monkeypatch.setattr(edith.ollama, "chat", lambda **k: iter([part("Hello")]))
    assert edith.run("hi") == "Hello"


def test_sources_are_only_in_the_final_answer(monkeypatch):
    hit = {"source": "a.pdf", "page": 2, "distance": 0.1, "text": "x"}
    monkeypatch.setattr(edith, "search", lambda q: [hit])
    monkeypatch.setattr(edith.ollama, "chat", lambda **k: iter([part("Hello")]))
    seen = []
    assert edith.run("what is in my documents?", on_text=seen.append).endswith("Sources: a.pdf p.2")
    assert seen == ["Hello"]


@pytest.mark.parametrize("error", [KeyboardInterrupt, ConnectionError])
def test_interruption_is_passed_on(monkeypatch, error):
    def broken(**k):
        yield part("Hel")
        raise error

    monkeypatch.setattr(edith.ollama, "chat", broken)
    with pytest.raises(error):
        edith.run("hi", on_text=lambda t: None)
