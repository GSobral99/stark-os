from pathlib import Path
import ollama

MODEL = "llama3.2:3b"
BASE = Path("workspace").resolve()
BASE.mkdir(exist_ok=True)


def _safe(path: str) -> Path:
    p = (BASE / path).resolve()
    if not p.is_relative_to(BASE):
        raise ValueError("Path out of the safe designsted directory")
    return p


def list_files(directory: str = ".") -> str:
    """Lists files and directories of a directory in the workspace.

    Args:
        directory: Relative path of the directory. Use "." for the workspace root.
    """
    try:
        items = [f.name + ("/" if f.is_dir() else "") for f in _safe(directory).iterdir()]
        return "\n".join(items) or "(empty)"
    except Exception as e:
        return f"Error: {e}"


def create_directory(name: str) -> str:
    """Creates a new directory inside the workspace.

    Args:
        name: Name or directory path (to create).
    """
    try:
        _safe(name).mkdir(parents=True, exist_ok=True)
        return f"Directory '{name}' created."
    except Exception as e:
        return f"Error: {e}"


MAX_CHARS = 4000

def read_file(path: str) -> str:
    """Reads the text content of a file in the workspace.

    Args:
        path: Relative path of the file inside the workspace.
    """
    try:
        p = _safe(path)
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


"""
def write_file():
"""

TOOLS = {"list_files": list_files,
         "create_directory": create_directory,
         "read_file": read_file,
}

SYSTEM = (
    "You are J.A.R.V.I.S., an automation system. "
    "Use the available tools to carry out the user's requests. "
    "Respond in the language spoken by the user, keeping your answers brief."
)


def run(request: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": request},
    ]
    for _ in range(5):  # step limit
        r = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()))
        msg = r.message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content
        for call in msg.tool_calls:
            fn = TOOLS.get(call.function.name)
            result = fn(**call.function.arguments) if fn else "Unkown tool."
            messages.append(
                {"role": "tool", "tool_name": call.function.name, "content": str(result)}
            )
    return "Too many steps, I stopped."