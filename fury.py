import ollama
from logger import log

MODEL = "llama3.2:3b"
AGENT_NAMES = ("jarvis", "edith")
DEFAULT = "edith"

ROUTER_PROMPT = (
    "You are a router. Reply with ONE word: jarvis or edith.\n"
    "jarvis = ONLY when the user wants to create, list, read, write or find files/folders "
    "on the computer, or asks for the current date or time.\n"
    "edith = everything else (questions, explanations, general knowledge, chat).\n\n"
    "Examples:\n"
    "Create a folder for my photos -> jarvis\n"
    "What files do I have? -> jarvis\n"
    "Where is that folder? -> jarvis\n"
    "Read the file test.txt -> jarvis\n"
    "Write a file called todo.txt with my tasks -> jarvis\n"
    "What time is it? -> jarvis\n"
    "What is a RAG file? -> edith\n"
    "How does an embedding work? -> edith\n"
    "What is your knowledge cutoff? -> edith\n\n"
    "Request: {request} ->"
)


def route(request: str) -> str:
    r = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": ROUTER_PROMPT.format(request=request)}],
        options={"temperature": 0},
    )
    raw = r.message.content.strip().lower()
    choice = next((n for n in AGENT_NAMES if n in raw), DEFAULT)
    log.info(f"ROUTER | request={request!r} | raw={raw!r} | chosen={choice}")
    return choice