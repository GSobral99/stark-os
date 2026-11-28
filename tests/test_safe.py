import pytest
from agents.jarvis import _safe, BASE


def test_inside_workspace():
    assert _safe("notes/a.txt").is_relative_to(BASE)


def test_blocks_parent_directory():
    with pytest.raises(ValueError):
        _safe("../secret.txt")


def test_blocks_absolute_path():
    with pytest.raises(ValueError):
        _safe("/etc/passwd")