import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

LOG_PATH = Path("logs") / "stark.log"
TS_FMT = "%Y-%m-%d %H:%M:%S"
TOOL_RE = re.compile(r"^TOOL \| \w+ \| (\w+)\(")
DIST_RE = re.compile(r"distance=([\d.]+)")
CHOSEN_RE = re.compile(r"chosen=(\w+)")

def parse_log(lines: list[str]) -> dict:
    sessions, chains, scan_findings = 0, 0, 0
    answered, tools = Counter(), Counter()
    rag_best: list[float] = []
    latencies: dict[str, list[float]] = defaultdict(list)
    start = None  # início do pedido em curso
    in_rag = False

    for line in lines:
        ts_text, sep, rest = line.partition(" | ")
        if not sep:
            continue
        try:
            ts = datetime.strptime(ts_text.strip(), TS_FMT)
        except ValueError:
            continue
        rest = rest.strip()

        if rest.startswith("RAG |"):
            m = DIST_RE.search(rest)
            if m:
                d = float(m.group(1))
                if in_rag:  # mesma pesquisa: fica com a melhor
                    rag_best[-1] = min(rag_best[-1], d)
                else:
                    rag_best.append(d)
                in_rag = True
            continue
        in_rag = False

        if rest.startswith("=== SESSION START"):
            sessions += 1
            start = None
        elif rest.startswith("ROUTER |"):
            start = ts
        elif rest.startswith("CHAIN |") and "topic=" in rest:
            chains += 1
            start = ts
        elif rest.startswith("TOOL |"):
            m = TOOL_RE.match(rest)
            if m:
                tools[m.group(1)] += 1
        elif rest.startswith("ULTRON | scan"):
            scan_findings += 1
        elif rest.startswith("RESPONSE |"):
            parts = rest.split(" | ", 2)
            agent = parts[1] if len(parts) > 1 else "?"
            answered[agent] += 1
            if start is not None:
                latencies[agent].append((ts - start).total_seconds())
            start = None

    return {
        "sessions": sessions,
        "answered": answered,
        "tools": tools,
        "chains": chains,
        "scan_findings": scan_findings,
        "rag_best": rag_best,
        "latencies": dict(latencies),
    }


def format_log(s: dict) -> str:
    lines = [f"Sessions: {s['sessions']}"]
    if s["answered"]:
        lines.append(
            "Answered requests per agent: "
            + ", ".join(f"{a} {n}" for a, n in s["answered"].most_common())
        )
    lines.append(f"EDITH -> ULTRON chains: {s['chains']}")
    if s["tools"]:
        lines.append("JARVIS tool calls: " + ", ".join(f"{t} {n}" for t, n in s["tools"].most_common()))
    lines.append(f"ULTRON static scan findings: {s['scan_findings']}")
    d = s["rag_best"]
    if d:
        lines.append(
            f"RAG searches: {len(d)} (best-chunk distance: min {min(d):.3f}, "
            f"mean {sum(d) / len(d):.3f}, max {max(d):.3f}; lower is more similar)"
        )
    if s["latencies"]:
        lines.append("Average response time (seconds):")
        for agent, vals in sorted(s["latencies"].items()):
            lines.append(f"- {agent}: {sum(vals) / len(vals):.1f}s over {len(vals)} requests")
    return "\n".join(lines)

def analyze_log(path: Path = LOG_PATH) -> str:
    if not path.is_file():
        return "Error: no log file yet (logs/stark.log)."
    text = path.read_text(encoding="utf-8", errors="replace")
    return format_log(parse_log(text.splitlines()))