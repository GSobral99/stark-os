import re

import ollama
from tools.web import wants_web
from logger import log

MODEL = "llama3.2:3b"
AGENT_NAMES = ("jarvis", "edith", "ultron", "friday")
DEFAULT = "edith"

FILE_RE = re.compile(r"[\w./\\-]+\.(\w{1,5})\b")
CODE_EXT = {"py", "js", "ts", "java", "c", "cpp", "go", "rs", "php", "sh"}
DATA_EXT = {"csv", "json"}
TEXT_EXT = {"txt", "md"}

CREATE_RE = re.compile(r"\b(create|write|save|cria|criar|escreve|guarda)\b", re.I)
REVIEW_RE = re.compile(
    r"review|audit|vulnerab|secur|\bsafe\b|injection|optimi[sz]e|\bbugs?\b|"
    r"revê|revis|segurança|seguranca|seguro|otimiz",
    re.I,
)
TIME_RE = re.compile(
    r"what time is it|today'?s date|what'?s the date|what is the date|"
    r"que horas|que dia [ée] hoje",
    re.I,
)
FRIDAY_RE = re.compile(
    r"how much (ram|memory|cpu|disk)|\bmy (cpu|ram|memory|disk|computer)\b|"
    r"\bprocesses\b|\bprocessos\b|quanta? (ram|mem[óo]ria|disco)|"
    r"(analy[sz]e|analisa|summari[sz]e|resume) (the |o )?(stark )?(logs?|registos?)\b|"
    r"quantas vezes|how many times",
    re.I,
)
DOC_RE = re.compile(
    r"\b(my|the) (documents?|pdfs?|slides|course|lectures?)\b|"
    r"\b(meus?|minhas?|o|os) (documentos?|pdfs?|apontamentos|slides)\b",
    re.I,
)
THEORY_RE = re.compile(
    r"^\s*(what is|what are|what's|why is|why are|how do i|how does|how do|"
    r"explain|explica|o que [ée]|como (funciona|se)|porque|por que)\b",
    re.I,
)

ROUTER_PROMPT = (
    "You are a router. Reply with ONE word: jarvis, edith, ultron or friday.\n"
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
    "Where is that folder? -> jarvis\n"
    "Review the code in app.py -> ultron\n"
    "How much RAM am I using? -> friday\n"
    "What is a RAG file? -> edith\n"
    "What is your knowledge cutoff? -> edith\n\n"
    "Request: {request} ->"
)


def rule_route(request: str) -> str | None:
    """Deterministic rules. Returns an agent name, or None if no rule applies."""
    if wants_web(request):
        return "edith"
    
    exts = [
        m.group(1).lower()
        for m in FILE_RE.finditer(request)
        if m.group(1).lower() in CODE_EXT | DATA_EXT | TEXT_EXT
    ]
    if exts:
        ext = exts[0]
        rest = FILE_RE.sub(" ", request)  # sem o nome do ficheiro ("vulnerable.py" não conta)
        if ext in DATA_EXT:
            return "friday"
        if CREATE_RE.search(rest):
            return "jarvis"
        if ext in CODE_EXT and REVIEW_RE.search(rest):
            return "ultron"
        return "jarvis"
    if TIME_RE.search(request):
        return "jarvis"
    if FRIDAY_RE.search(request):
        return "friday"
    if DOC_RE.search(request):
        return "edith"
    if THEORY_RE.search(request):
        return "edith"
    return None


def route_info(request: str) -> tuple[str, str]:
    choice = rule_route(request)
    if choice:
        log.info(f"ROUTER | request={request!r} | rule | chosen={choice}")
        return choice, "rule"

    r = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": ROUTER_PROMPT.format(request=request)}],
        options={"temperature": 0},
    )
    raw = r.message.content.strip().lower()
    found = {n: raw.find(n) for n in AGENT_NAMES if n in raw}
    choice = min(found, key=found.get) if found else DEFAULT
    log.info(f"ROUTER | request={request!r} | llm raw={raw!r} | chosen={choice}")
    return choice, "llm"


def route(request: str) -> str:
    return route_info(request)[0]