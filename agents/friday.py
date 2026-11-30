import re

import ollama

from logger import log
from tools import data, logs
from tools import system as sysinfo

MODEL = "llama3.2:3b"

TABLE_RE = re.compile(r"[\w./\\-]+\.(?:csv|json)\b", re.IGNORECASE)
LOG_RE = re.compile(r"\b(logs?|registos?)\b", re.IGNORECASE)
SYSTEM_RE = re.compile(
    r"\b(cpu|ram|memory|memória|memoria|disk|disco|process(?:es)?|processos?|performance)\b",
    re.IGNORECASE,
)

SYSTEM = (
    "You are F.R.I.D.A.Y., a monitoring and data-analysis assistant. "
    "Answer the user's request using ONLY the data provided. "
    "Copy numbers exactly as they appear and keep their units; never add units, "
    "currencies or meanings that are not in the data. "
    "RAG distances measure similarity, not time. "
    "Processes tagged as Stark's own are part of this system: do not suggest closing them. "
    "Give a recommendation only if the data contains an Alerts line. "
    "Mention the Alerts and Suggestion lines if they exist. "
    "Do not judge whether a value is good, bad, fast or slow unless the data says so. "
    "Be concise: 2 to 4 sentences. Reply in the user's language."
)

HELP = (
    "I can check system resources (CPU, RAM, disk), analyze Stark's log, or summarize "
    "a CSV/JSON file in the workspace. Try: 'how much RAM am I using?', "
    "'analyze the log' or 'summarize sales.csv'."
)


def pick(request: str) -> tuple[str, str | None]:
    m = TABLE_RE.search(request)
    if m:
        return "table", m.group(0)
    if LOG_RE.search(request):
        return "log", None
    if SYSTEM_RE.search(request):
        return "system", None
    return "none", None


def run(request: str, history: list | None = None, facts: str = "") -> str:
    kind, arg = pick(request)
    if kind == "table":
        data_text = data.summarize_table(arg)
    elif kind == "log":
        data_text = logs.analyze_log()
    elif kind == "system":
        data_text = sysinfo.format_system()
    else:
        return HELP

    log.info(f"FRIDAY | {kind} | {request!r}")
    if data_text.startswith("Error"):
        return data_text

    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Request: {request}\n\nData:\n{data_text}"},
    ]
    r = ollama.chat(
        model=MODEL,
        messages=messages,
        options={"temperature": 0, "num_ctx": 4096, "num_predict": 250},
    )
    return f"{r.message.content}\n\nData:\n{data_text}"