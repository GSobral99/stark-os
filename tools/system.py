from collections import Counter
from pathlib import Path

import psutil


def system_stats() -> dict:
    vm = psutil.virtual_memory()
    disk_root = Path.cwd().anchor or "/"
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "cpu_cores": psutil.cpu_count(logical=True),
        "ram_total_gb": round(vm.total / 1024**3, 1),
        "ram_used_gb": round((vm.total - vm.available) / 1024**3, 1),
        "ram_percent": vm.percent,
        "disk_root": disk_root,
        "disk_percent": psutil.disk_usage(disk_root).percent,
    }

NOTES = {
    "llama-server.exe": "Stark's own local model server",
    "ollama.exe": "Stark's own local model server",
    "ollama app.exe": "Ollama tray app",
    "memcompression": "Windows memory compression; a high value means memory pressure",
}


def alerts(s: dict) -> list[str]:
    out = []
    if s["ram_percent"] >= 85:
        out.append(f"RAM is at {s['ram_percent']}%")
    if s["cpu_percent"] >= 85:
        out.append(f"CPU is at {s['cpu_percent']}%")
    if s["disk_percent"] >= 90:
        out.append(f"Disk is at {s['disk_percent']}%")
    return out

def top_processes(n: int = 5) -> list[tuple[str, int]]:
    """Top processes by RAM (MB), summing processes with the same name."""
    totals = Counter()
    for p in psutil.process_iter(["name", "memory_info"]):
        mi = p.info.get("memory_info")
        if mi:
            totals[p.info.get("name") or "?"] += mi.rss
    return [(name, round(rss / 1024**2)) for name, rss in totals.most_common(n)]


def tips(s: dict, procs: list[tuple[str, int]]) -> list[str]:
    out = []
    if s["ram_percent"] >= 85:
        heavy = [n for n, mb in procs if n.lower() not in NOTES and mb >= 200]
        if heavy:
            out.append("Close or restart: " + ", ".join(heavy[:3]))
        out.append("Keep only one model loaded in Ollama and close other heavy apps while testing")
    if s["disk_percent"] >= 90:
        out.append("Free disk space: run 'ollama list' and remove unused models with 'ollama rm <name>'")
    return out


def format_system() -> str:
    s = system_stats()
    procs = top_processes()
    lines = [
        f"CPU: {s['cpu_percent']}% ({s['cpu_cores']} logical cores)",
        f"RAM: {s['ram_used_gb']} / {s['ram_total_gb']} GB ({s['ram_percent']}%)",
        f"Disk ({s['disk_root']}): {s['disk_percent']}% used",
        "Top processes by RAM:",
    ]
    for name, mb in procs:
        note = NOTES.get(name.lower())
        lines.append(f"- {name}: {mb} MB" + (f" [{note}]" if note else ""))
    found = alerts(s)
    if found:
        lines.append("Alerts: " + "; ".join(found))
    for t in tips(s, procs):
        lines.append(f"Suggestion: {t}")
    return "\n".join(lines)