import pytest
from tools.files import safe_path, BASE


def test_inside_workspace():
    assert safe_path("notes/a.txt").is_relative_to(BASE)


def test_blocks_parent_directory():
    with pytest.raises(ValueError):
        safe_path("../secret.txt")


def test_blocks_absolute_path():
    with pytest.raises(ValueError):
        safe_path("/etc/passwd")