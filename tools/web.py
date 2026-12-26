import json
import os
import re
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

USAGE_PATH = Path("data") / "web_usage.json"
MONTHLY_LIMIT = 900   # margem de segurança sobre os 1000 créditos do plano gratuito
SESSION_LIMIT = 10    # protege contra ciclos e abusos numa sessão
MAX_RESULTS = 3
MAX_CHARS = 600       # por resultado: o contexto de um 3B é curto
MAX_QUERY = 400
MAX_EXCERPT = 200

_session_count = 0

FILE_RE = re.compile(r"[\w./\\-]+\.\w{1,5}\b")
WEB_RE = re.compile(
    r"\b(search|look up|find|google)\b.*\b(on the web|on the internet|on the net|online|the web)\b|"
    r"\b(web|online|internet) search\b|"
    r"\b(pesquisa|pesquisar|procura|procurar)\b.*\b(na web|na internet|na net|online)\b|"
    r"\bpesquisa (web|online)\b",
    re.IGNORECASE,
)

_PLACE = r"(?:(?:on |in )?the (?:web|internet|net)|online|na (?:web|internet|net))"
PREFIX_RE = re.compile(
    r"^\s*(?:(?:please|can you|could you|por favor|podes)\s+)*"
    r"(?:(?:search|look up|find|google|pesquisa|pesquisar|procura|procurar)\s+" + _PLACE +
    r"|(?:web|online|internet) search|pesquisa (?:web|online)"
    r"|(?:search(?: for)?|look up|find|google|pesquisa|pesquisar|procura|procurar)(?=\s.*\b" + _PLACE + r"\W*$))"
    r"\b\s*:?\s*(?:(?:for|about|sobre|por)\b\s*)?",
    re.IGNORECASE,
)
SUFFIX_RE = re.compile(r"\s+" + _PLACE + r"\W*$", re.IGNORECASE)

RECENT_RE = re.compile(
    r"\b(latest|newest|most recent|recent|recently|currently|today|this (?:week|month|year)|"
    r"current (?:version|release|price|status|news)|"
    r"mais recentes?|recentes?|recentemente|atual|atuais|atualmente|hoje|"
    r"[úu]ltim[ao]s? (?:vers(?:ão|ao|ões|oes)|not[íi]cias?|novidades?)|"
    r"est[ea] (?:semana|m[êe]s|ano))\b",
    re.IGNORECASE,
)


class WebSearchError(Exception):
    pass


def wants_web(text: str) -> bool:
    """True only when the user explicitly asks for a web search."""
    cleaned = FILE_RE.sub(" ", text)  # "online.txt" não conta
    return bool(WEB_RE.search(cleaned))


def wants_recent(text: str) -> bool:
    """True when the answer depends on fresh information."""
    return bool(RECENT_RE.search(text))


def clean_query(text: str) -> str:
    """Removes the "search the web for" wording, which only adds noise to the search."""
    prefix = PREFIX_RE.match(text)
    if not prefix:
        return text.strip()
    rest = text[prefix.end():]
    if not wants_web(prefix.group()):  # "look up X online": o "online" está no fim
        rest = SUFFIX_RE.sub("", rest)
    return rest.strip() or text.strip()


def excerpt(content: str, query: str) -> str:
    """The sentence of a result that best matches the query, copied as it is.
    Chosen in code, so the user can check the model's citations against it."""
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 3}
    pieces = [
        " ".join("".join(c if c.isprintable() else " " for c in p).split()).strip("#*| ")
        for p in re.split(r"\n+|(?<=[.!?])\s+|\[\.\.\.\]", content)
    ]

    def score(piece: str) -> tuple[int, bool]:
        found = words & set(re.findall(r"\w+", piece.lower()))
        return len(found), any(c.isdigit() for c in piece)  # empate: prefere factos com números

    best = max(pieces, key=score)
    return best if len(best) <= MAX_EXCERPT else best[:MAX_EXCERPT].rstrip() + "..."


def _load_usage() -> dict:
    month = datetime.now().strftime("%Y-%m")
    try:
        data = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
        if data.get("month") == month:
            return data
    except (OSError, ValueError):
        pass
    return {"month": month, "count": 0}


def _save_usage(data: dict) -> None:
    USAGE_PATH.parent.mkdir(exist_ok=True)
    USAGE_PATH.write_text(json.dumps(data), encoding="utf-8")


def usage_text() -> str:
    return f"{_load_usage()['count']}/{MONTHLY_LIMIT} credits used this month (local count)"


def search(query: str) -> list[dict]:
    """Searches the web. Requests for recent information only look at the last year;
    if that finds nothing, the search is repeated without the filter (a 2nd credit)."""
    if wants_recent(query):
        results = _search_once(query, time_range="year")
        if results:
            return results
    return _search_once(query)


def _search_once(query: str, **filters) -> list[dict]:
    """Basic Tavily search (1 credit). Raises WebSearchError with a readable message."""
    global _session_count

    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise WebSearchError("TAVILY_API_KEY is not set. Add it to the .env file.")
    usage = _load_usage()
    if usage["count"] >= MONTHLY_LIMIT:
        raise WebSearchError(f"monthly limit of {MONTHLY_LIMIT} searches reached.")
    if _session_count >= SESSION_LIMIT:
        raise WebSearchError(f"session limit of {SESSION_LIMIT} searches reached. Restart to continue.")

    try:
        from tavily import InvalidAPIKeyError, TavilyClient, UsageLimitExceededError
    except ImportError:
        raise WebSearchError("the tavily-python package is not installed.")

    try:
        response = TavilyClient(api_key=key).search(
            query=query[:MAX_QUERY],
            search_depth="basic",  # explícito: o automático pode escolher "advanced" (2 créditos)
            max_results=MAX_RESULTS,
            include_answer=False,
            include_raw_content=False,
            **filters,
        )
    except InvalidAPIKeyError:
        raise WebSearchError("invalid Tavily API key.")
    except UsageLimitExceededError:
        raise WebSearchError("Tavily usage limit exceeded for this plan.")
    except Exception as e:
        raise WebSearchError(f"{type(e).__name__}: {e}")

    usage["count"] += 1
    _save_usage(usage)
    _session_count += 1

    return [
        {
            "title": r.get("title") or "",
            "url": r.get("url") or "",
            "content": (r.get("content") or "")[:MAX_CHARS],
        }
        for r in response.get("results", [])[:MAX_RESULTS]
    ]