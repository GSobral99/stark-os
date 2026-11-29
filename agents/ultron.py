import re
import ollama
from logger import log
from tools.common import now_str
from tools.files import read_file

MODEL = "qwen2.5-coder:3b"

CHECKS = [
    (r"\beval\s*\(", "use of eval()"),
    (r"\bexec\s*\(", "use of exec()"),
    (r"shell\s*=\s*True", "subprocess with shell=True"),
    (r"pickle\.loads?\s*\(", "unsafe deserialization (pickle)"),
    (r"yaml\.load\s*\(", "yaml.load without SafeLoader"),
    (r"verify\s*=\s*False", "TLS verification disabled"),
    (r"(api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]+['\"]",
     "possible hardcoded secret"),
    (r"(select|insert|update|delete)\b.*['\"]\s*\+|f['\"].*(select|insert|update|delete)\b.*\{",
     "possible SQL built by string concatenation"),
]

SYSTEM = (
    "You are U.L.T.R.O.N., a strict, analytical code reviewer focused on security. "
    "Review the code the user gives you. It comes with line numbers. "
    "List each problem with: severity (HIGH/MEDIUM/LOW), line number, the issue, "
    "and a short fix. Only report real problems visible in the code. "
    "Never invent lines or code. If you find nothing, say so. "
    "Reply in the user's language. Be concise."
)

FILE_RE = re.compile(r"[\w./\\-]+\.(?:py|js|ts|java|c|cpp|go|rs|php|sh)\b")


def find_path(request: str) -> str | None:
    m = FILE_RE.search(request)
    return m.group(0) if m else None


def scan(code: str) -> list[tuple[int, str]]:
    findings = []
    for n, line in enumerate(code.splitlines(), start=1):
        for pattern, msg in CHECKS:
            if re.search(pattern, line, re.IGNORECASE):
                findings.append((n, msg))
    return findings


def run(request: str, history: list | None = None) -> str:
    path = find_path(request)
    if path:
        code = read_file(path)
        if code.startswith("Error"):
            return code
        source = path
    elif "\n" in request:
        code, source = request, "pasted code"
    else:
        return "Tell me which file to review (e.g. 'review app.py') or paste the code."

    findings = scan(code)
    for n, msg in findings:
        log.info(f"ULTRON | scan | {source}:{n} | {msg}")

    numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(code.splitlines(), start=1))
    hints = ""
    if findings:
        hints = "\n\nAutomated scan hints:\n" + "\n".join(
            f"- line {n}: {msg}" for n, msg in findings
        )
    user = f"{request}\n\nFile: {source}\n```\n{numbered}\n```{hints}"

    messages = [{"role": "system", "content": f"{SYSTEM}\nCurrent date and time: {now_str()}."}]
    messages += (history or [])[-4:]
    messages.append({"role": "user", "content": user})
    r = ollama.chat(
        model=MODEL,
        messages=messages,
        options={"temperature": 0, "num_ctx": 4096},
    )
    answer = r.message.content
    if findings:
        answer += "\n\nStatic scan: " + "; ".join(f"line {n}: {msg}" for n, msg in findings)
    return answer