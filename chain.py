from agents import edith, ultron
from logger import log
from tools.files import read_file

TOPICS = {
    "sql injection": ("sql",),
    "injeção de sql": ("sql",),
    "command injection": ("command", "shell", "os.system", "subprocess"),
    "injeção de comandos": ("command", "shell", "os.system", "subprocess"),
    "path traversal": ("path",),
    "xss": ("xss", "cross-site"),
    "cross-site scripting": ("xss", "cross-site"),
    "csrf": ("csrf",),
    "hardcoded secret": ("secret",),
    "segredo no código": ("secret",),
    "deserialization": ("deserializ", "pickle", "yaml"),
    "desserialização": ("deserializ", "pickle", "yaml"),
    "weak hash": ("hash", "md5", "sha1"),
    "weak cryptography": ("hash", "md5", "sha1", "crypto"),
    "criptografia fraca": ("hash", "md5", "sha1", "crypto"),
}


def match(request: str) -> str | None:
    """Returns the vulnerability topic if the request has a code file AND a topic."""
    if ultron.find_path(request) is None:
        return None
    r = request.lower()
    return next((t for t in TOPICS if t in r), None)


def run(request: str, topic: str, progress=None) -> list[tuple[str, str]]:
    """Returns the chain steps as (agent, text). `progress(agent)` is called before each step."""
    path = ultron.find_path(request)
    check = read_file(path)
    if check.startswith("Error"):
        return [("ultron", check)]  # ficheiro inexistente: não gasta o modelo

    log.info(f"CHAIN | topic={topic} | file={path}")
    if progress:
        progress("edith")
    explanation = edith.explain(topic, request)
    log.info(f"CHAIN | edith | {explanation[:200]!r}")

    if progress:
        progress("ultron")
    review = ultron.run(request, context=explanation, focus=TOPICS[topic])
    log.info(f"CHAIN | ultron | {review[:200]!r}")

    return [("edith", explanation), ("ultron", review)]