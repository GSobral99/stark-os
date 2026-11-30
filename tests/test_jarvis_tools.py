import pytest

from agents import jarvis
from tools import files


@pytest.fixture(autouse=True)
def tmp_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(files, "BASE", tmp_path.resolve())
    return tmp_path


def test_write_and_read():
    assert "created" in jarvis.write_file("a.txt", "hello")
    assert files.read_file("a.txt") == "hello"


def test_write_does_not_overwrite_by_default():
    jarvis.write_file("a.txt", "one")
    assert jarvis.write_file("a.txt", "two").startswith("Error")
    assert files.read_file("a.txt") == "one"


def test_overwrite_true():
    jarvis.write_file("a.txt", "one")
    assert "overwritten" in jarvis.write_file("a.txt", "two", overwrite=True)
    assert files.read_file("a.txt") == "two"


def test_overwrite_string_false_does_not_overwrite():
    jarvis.write_file("a.txt", "one")
    assert jarvis.write_file("a.txt", "two", overwrite="False").startswith("Error")
    assert files.read_file("a.txt") == "one"


def test_write_blocks_path_traversal(tmp_workspace):
    assert jarvis.write_file("../evil.txt", "x").startswith("Error")
    assert not (tmp_workspace.parent / "evil.txt").exists()


def test_create_directory(tmp_workspace):
    assert "created" in jarvis.create_directory("notes/ideas")
    assert (tmp_workspace / "notes" / "ideas").is_dir()