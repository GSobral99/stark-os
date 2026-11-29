import re

from tools import memory

REMEMBER_RE = re.compile(
    r"^(?:remember(?:\s+that)?|lembra-te(?:\s+que)?|lembra(?:\s+que)?)\s+(.+)$",
    re.IGNORECASE,
)
FORGET_RE = re.compile(r"^/forget\s+(\d+)$", re.IGNORECASE)


def handle(request: str) -> str | None:
    """Memory commands handled by code. Returns None if it is not a command."""
    text = request.strip()

    m = REMEMBER_RE.match(text)
    if m:
        fact = m.group(1).strip()
        fact_id = memory.add_fact(fact)
        return f"Saved (#{fact_id}): {fact}" if fact_id else "I already know that."

    if text.lower() in ("/facts", "/memory"):
        facts = memory.list_facts()
        if not facts:
            return "No facts stored yet."
        return "\n".join(f"#{f['id']}: {f['text']}" for f in facts)

    m = FORGET_RE.match(text)
    if m:
        return "Forgotten." if memory.forget(int(m.group(1))) else "No fact with that id."

    return None