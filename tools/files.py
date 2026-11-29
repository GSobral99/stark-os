from pathlib import Path

BASE = Path("workspace").resolve()
BASE.mkdir(exist_ok=True)
MAX_CHARS = 4000


def safe_path(path: str) -> Path:
    p = (BASE / path).resolve()
    if not p.is_relative_to(BASE):
        raise ValueError("Path out of the safe designated directory")
    return p


def list_files(directory: str = ".") -> str:
    """Lists files and directories of a directory in the workspace.

    Args:
        directory: Relative path of the directory. Use "." for the workspace root.
    """
    try:
        items = [f.name + ("/" if f.is_dir() else "") for f in safe_path(directory).iterdir()]
        return "\n".join(items) or "(empty)"
    except Exception as e:
        return f"Error: {e}"


def read_file(path: str) -> str:
    """Reads the text content of a file in the workspace.

    Args:
        path: Relative path of the file inside the workspace.
    """
    try:
        p = safe_path(path)
        if not p.is_file():
            return f"Error: '{path}' is not a file or does not exist."
        text = p.read_text(encoding="utf-8")
        if len(text) > MAX_CHARS:
            return text[:MAX_CHARS] + f"\n...[truncated, file has {len(text)} characters]"
        return text or "(empty file)"
    except UnicodeDecodeError:
        return "Error: this file is not a readable text file."
    except Exception as e:
        return f"Error: {e}"