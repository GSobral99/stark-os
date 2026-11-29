import json
import re
import ollama
from logger import log
from tools.common import now_str
from tools.files import read_file

MODEL = "qwen2.5-coder:3b"

CHECKS = [
    (r"\beval\s*\(", "use of eval()"),
    (r"\bexec\s*\(", "use of exec()"),
    (r"os\.system\s*\(", "use of os.system() (command injection risk)"),
    (r"shell\s*=\s*True", "subprocess with shell=True"),
    (r"pickle\.loads?\s*\(", "unsafe deserialization (pickle)"),
    (r"yaml\.load\s*\(", "yaml.load without SafeLoader"),
    (r"verify\s*=\s*False", "TLS verification disabled"),
    (r"hashlib\.(md5|sha1)\s*\(", "weak hash function (md5/sha1)"),
    (r"open\s*\([^)]*\+", "file path built by concatenation (possible path traversal)"),
    (r"open\s*\(\s*f['\"]", "file path built with f-string (possible path traversal)"),
    (r"(api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]+['\"]",
     "possible hardcoded secret"),
    (r"(select|insert|update|delete)\b.*['\"]\s*\+|f['\"].*(select|insert|update|delete)\b.*\{",
     "possible SQL built by string concatenation"),
]

SYSTEM = (
    "You are U.L.T.R.O.N., a strict code reviewer focused ONLY on security vulnerabilities. "
    "The code comes with line numbers. Report only real security problems visible in the "
    "code: injection, unsafe command execution, unsafe deserialization, weak cryptography, "
    "path traversal, hardcoded secrets, disabled TLS verification. "
    "Do NOT report missing error handling, style, performance, type hints or missing file "
    "checks. Python integers do not overflow. Report each line at most once. "
    "If there are no security problems, return an empty list. "
    "Write 'issue' and 'fix' briefly, in the user's language."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
                    "line": {"type": "integer"},
                    "issue": {"type": "string"},
                    "fix": {"type": "string"},
                },
                "required": ["severity", "line", "issue", "fix"],
            },
        }
    },
    "required": ["issues"],
}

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


def render(issues: list[dict], n_lines: int) -> str:
    seen, out = set(), []
    for it in issues:
        line = it.get("line")
        if not isinstance(line, int) or not 1 <= line <= n_lines or line in seen:
            continue  # linha inventada ou repetida
        seen.add(line)
        out.append(
            f"[{it.get('severity', '?')}] line {line}: {it.get('issue', '')}\n"
            f"    Fix: {it.get('fix', '')}"
        )
    return "\n\n".join(out) or "No security issues found by the model."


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

    lines = code.splitlines()
    numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(lines, start=1))
    if findings:
        hints = "\n\nAutomated scan hints:\n" + "\n".join(
            f"- line {n}: {msg}" for n, msg in findings
        )
    else:
        hints = (
            "\n\nThe automated scan found nothing. Only report a problem if you are "
            "certain it is a real security vulnerability."
        )
    user = f"File: {source}\n```\n{numbered}\n```{hints}"

    # sem histórico: cada revisão é independente e o histórico só confundia o modelo
    messages = [
        {"role": "system", "content": f"{SYSTEM}\nCurrent date and time: {now_str()}."},
        {"role": "user", "content": user},
    ]
    r = ollama.chat(
        model=MODEL,
        messages=messages,
        format=SCHEMA,
        options={"temperature": 0, "num_ctx": 4096},
    )
    try:
        answer = render(json.loads(r.message.content).get("issues", []), len(lines))
    except (json.JSONDecodeError, AttributeError):
        answer = r.message.content

    if findings:
        answer += "\n\nStatic scan: " + "; ".join(f"line {n}: {msg}" for n, msg in findings)
    return answer