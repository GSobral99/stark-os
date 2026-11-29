import pytest

import commands
from tools import memory


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "DB_PATH", tmp_path / "test.db")


def test_add_and_list():
    assert memory.add_fact("my name is Ana") is not None
    assert [f["text"] for f in memory.list_facts()] == ["my name is Ana"]


def test_duplicate_ignored():
    memory.add_fact("I like tea")
    assert memory.add_fact("i like TEA") is None
    assert len(memory.list_facts()) == 1


def test_forget():
    fact_id = memory.add_fact("temporary")
    assert memory.forget(fact_id) is True
    assert memory.forget(fact_id) is False
    assert memory.list_facts() == []



def test_facts_block():
    assert memory.facts_block() == ""
    memory.add_fact("I study cybersecurity")
    assert "cybersecurity" in memory.facts_block()

def test_recent_messages_order():
    memory.save_message("user", "a")
    memory.save_message("assistant", "b", "edith")
    assert [m["content"] for m in memory.recent_messages(2)] == ["a", "b"]


def test_remember_commands_en_pt():
    assert commands.handle("remember that I like tea").startswith("Saved")
    assert commands.handle("lembra-te que o meu curso é cibersegurança").startswith("Saved")


def test_normal_question_is_not_a_command():
    assert commands.handle("what is SQL injection?") is None