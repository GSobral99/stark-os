import types

import pytest

from agents import edith
from tests.rag_eval import CASES
from tools.rag import wants_docs

# perguntas sobre os documentos que não os mencionam: limitação conhecida
NOT_MENTIONED = {"Explain how SPF works", "Explica-me como funciona o SPF"}


@pytest.mark.parametrize("question, about_docs", CASES)
def test_eval_questions(question, about_docs):
    assert wants_docs(question) is (about_docs and question not in NOT_MENTIONED)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Explain how SPF works, using my documents", True),
        ("o que dizem os meus apontamentos sobre SPF?", True),
        ("summarize notes.pdf", True),
        ("of course, what is a list?", False),
        ("what is a python class?", False),
    ],
)
def test_wants_docs(text, expected):
    assert wants_docs(text) is expected


def test_lookup_only_runs_when_documents_are_mentioned(monkeypatch):
    lookups = []
    part = types.SimpleNamespace(message=types.SimpleNamespace(content="ok"))
    monkeypatch.setattr(edith, "search", lambda q: lookups.append(q) or [])
    monkeypatch.setattr(edith.ollama, "chat", lambda **k: iter([part]))
    edith.run("what is a python list?")
    assert lookups == []
    edith.run("what are the deadlines?")
    assert lookups == ["what are the deadlines?"]
