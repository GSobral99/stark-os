from pathlib import Path
import ollama
import json
from tools.common import get_time
from logger import log
from tools.files import BASE, safe_path, list_files, read_file
from ui import tool_call

MODEL = "llama3.2:3b"
BASE.mkdir(exist_ok=True)


def create_directory(name: str) -> str:
    """Creates a new directory inside the workspace.

    Args:
        name: Name or directory path (to create).
    """
    try:
        safe_path(name).mkdir(parents=True, exist_ok=True)
        return f"Directory '{name}' created."
    except Exception as e:
        return f"Error: {e}"



MAX_WRITE = 20000

def write_file(path: str, content: str, overwrite: bool = False) -> str:
    """Writes text to a file in the workspace. Fails if the file already exists, unless overwrite is true.

    Args:
        path: Relative path of the file inside the workspace.
        content: The text to write into the file.
        overwrite: Set to true only if the user explicitly asked to replace an existing file.
    """
    try:
        if isinstance(overwrite, str):
            overwrite = overwrite.strip().lower() == "true"
        if len(content) > MAX_WRITE:
            return f"Error: content too large ({len(content)} characters, max {MAX_WRITE})."
        p = safe_path(path)
        if p.is_dir():
            return f"Error: '{path}' is a directory."
        existed = p.exists()
        if existed and not overwrite:
            return f"Error: '{path}' already exists. Ask the user before overwriting."
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"File '{path}' {'overwritten' if existed else 'created'} ({len(content)} characters)."
    except Exception as e:
        return f"Error: {e}"

def _extract_text_calls(text: str) -> list[tuple[str, dict]]:
    """Fallback: some small models write the tool call as JSON text."""
    calls = []
    decoder = json.JSONDecoder()
    i = 0
    while True:
        i = text.find("{", i)
        if i == -1:
            break
        try:
            obj, end = decoder.raw_decode(text[i:])
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict) and obj.get("name") in TOOLS:
            args = obj.get("parameters") or obj.get("arguments") or {}
            if isinstance(args, dict):
                calls.append((obj["name"], args))
        i += end
    return calls

TOOLS = {"list_files": list_files,
         "create_directory": create_directory,
         "read_file": read_file,
         "write_file": write_file,
         "get_time": get_time,
}

SYSTEM = (
    "You are J.A.R.V.I.S., an automation system. "
    "Use ONLY these tools: list_files, create_directory, read_file, write_file. "
    "Never invent tools or file contents. "
    "Never overwrite a file unless the user explicitly asks you to. "
    "If a tool returns an error, report it exactly. "
    "Call only the tools needed for the request, then stop calling tools. "
    "After a tool succeeds, confirm in one short sentence what you did. "
    "When asked to read a file, show its content and do nothing else. "
    "Use ONLY these tools: list_files, create_directory, read_file, write_file, get_time. "
    "Respond in the language spoken by the user, keeping your answers brief."
)


def run(request: str, history: list | None = None, facts: str = "") -> str:
    messages = [{"role": "system", "content": SYSTEM + facts}]
    messages += history or []
    messages.append({"role": "user", "content": request})
    done = set()  # fora do ciclo: deteta repetições entre passos
    for _ in range(5):  # step limit
        r = ollama.chat(
            model=MODEL,
            messages=messages,
            tools=list(TOOLS.values()),
            options={"temperature": 0},
        )
        msg = r.message
        messages.append(msg)
        calls = [(c.function.name, dict(c.function.arguments)) for c in (msg.tool_calls or [])]
        if not calls:
            calls = _extract_text_calls(msg.content or "")
        if not calls:
            return msg.content or "(no response)"
        errors = []
        for name, args in calls:
            key = (name, json.dumps(args, sort_keys=True))
            if key in done:
                continue
            done.add(key)
            fn = TOOLS.get(name)
            try:
                result = fn(**args) if fn else f"Error: unknown tool '{name}'."
            except TypeError as e:
                result = f"Error: wrong arguments ({e})"
            tool_call(name, args, result)
            log.info(f"TOOL | jarvis | {name}({args}) -> {str(result)[:200]!r}")
            messages.append({"role": "tool", "tool_name": name, "content": str(result)})
            if str(result).startswith("Error"):
                errors.append(str(result))
        if errors:
            return "\n".join(errors)
    return "Too many steps, I stopped."