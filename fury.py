import ollama
from logger import log

MODEL = "llama3.2:3b"
DEFAULT = "edith"
AGENT_NAMES = ("jarvis", "edith", "ultron", "friday")

ROUTER_PROMPT = (
    "You are a router. Reply with ONE word: jarvis, edith or ultron.\n"
    "jarvis = create, list, read or write files/folders on the computer, "
    "or the current date or time.\n"
    "ultron = review, audit or analyze SOURCE CODE files "
    "(bugs, security, vulnerabilities, optimization).\n"
    "friday = computer resources (CPU, RAM, disk, processes), analyzing the Stark log, "
    "or summarizing CSV/JSON data files.\n"
    "edith = everything else (questions, explanations, general knowledge, chat).\n\n"
    "Examples:\n"
    "Create a folder for my photos -> jarvis\n"
    "What files do I have? -> jarvis\n"
    "Read the file test.txt -> jarvis\n"
    "Write a file called todo.txt with my tasks -> jarvis\n"
    "What time is it? -> jarvis\n"
    "Review the code in app.py -> ultron\n"
    "Is there any vulnerability in login.py? -> ultron\n"
    "Check vulnerable.py for security problems -> ultron\n"
    "Faz uma revisão do ficheiro utils.py -> ultron\n"
    "What is a RAG file? -> edith\n"
    "How does an embedding work? -> edith\n"
    "What is SQL injection? -> edith\n"
    "How much RAM am I using? -> friday\n"
    "What is my CPU usage? -> friday\n"
    "Analyze the log file -> friday\n"
    "Summarize sales.csv -> friday\n"
    "Quanta memória está livre? -> friday\n"
    "What is RAM? -> edith\n"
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