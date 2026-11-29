from agents.friday import pick
from tools import data, logs
from tools.logs import parse_log
from tools.system import alerts
from tools.system import tips

LINES = [
    "2026-11-28 10:00:00 | === SESSION START ===",
    "2026-11-28 10:00:05 | ROUTER | request='x' | raw='edith' | chosen=edith",
    "2026-11-28 10:00:06 | RAG | a.pdf p1 | distance=0.300",
    "2026-11-28 10:00:15 | RESPONSE | edith | 'ok'",
    "2026-11-28 10:01:00 | ROUTER | request='y' | raw='jarvis' | chosen=jarvis",
    "2026-11-28 10:01:02 | TOOL | jarvis | list_files({'directory': '.'}) -> 'a'",
    "2026-11-28 10:01:04 | RESPONSE | jarvis | 'done'",
]


def test_pick():
    assert pick("summarize sales.csv please") == ("table", "sales.csv")
    assert pick("analyze the log")[0] == "log"
    assert pick("how much RAM am I using?")[0] == "system"
    assert pick("hello there")[0] == "none"
    assert pick("is there a login problem?")[0] == "none"  # 'login' não é 'log'


def test_parse_log():
    s = parse_log(LINES)
    assert s["sessions"] == 1
    assert dict(s["answered"]) == {"edith": 1, "jarvis": 1}
    assert s["rag_best"] == [0.3]
    assert s["tools"]["list_files"] == 1
    assert s["latencies"]["edith"] == [10.0]
    assert s["latencies"]["jarvis"] == [4.0]


def test_missing_log(tmp_path):
    assert logs.analyze_log(tmp_path / "nope.log").startswith("Error")


def test_summarize_csv(tmp_path, monkeypatch):
    (tmp_path / "s.csv").write_text("name,price\na,10\nb,20\n,30\n", encoding="utf-8")
    monkeypatch.setattr(data, "safe_path", lambda p: tmp_path / p)
    out = data.summarize_table("s.csv")
    assert "3 rows" in out and "price" in out and "name: 1" in out


def test_summarize_rejects_path_traversal():
    assert data.summarize_table("../secret.csv").startswith("Error")


def test_summarize_unsupported_type(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("hi", encoding="utf-8")
    monkeypatch.setattr(data, "safe_path", lambda p: tmp_path / p)
    assert data.summarize_table("a.txt").startswith("Error")

def test_unanswered_request_not_counted():
    s = parse_log(["2026-11-28 10:00:00 | ROUTER | request='x' | raw='friday' | chosen=friday"])
    assert sum(s["answered"].values()) == 0


def test_rag_best_per_lookup():
    lines = [
        "2026-11-28 10:00:06 | RAG | a.pdf p1 | distance=0.400",
        "2026-11-28 10:00:06 | RAG | a.pdf p2 | distance=0.300",
        "2026-11-28 10:00:20 | RESPONSE | edith | 'ok'",
        "2026-11-28 10:00:30 | RAG | a.pdf p5 | distance=0.500",
    ]
    assert parse_log(lines)["rag_best"] == [0.3, 0.5]


def test_alerts():
    s = {"ram_percent": 91, "cpu_percent": 10, "disk_percent": 50}
    assert alerts(s) == ["RAM is at 91%"]

def test_tips_skip_own_processes():
    s = {"ram_percent": 90, "disk_percent": 50}
    procs = [("llama-server.exe", 2000), ("opera.exe", 400), ("tiny.exe", 50)]
    out = tips(s, procs)
    assert "opera.exe" in out[0]
    assert "llama-server.exe" not in out[0] and "tiny.exe" not in out[0]


def test_tips_disk():
    assert any("ollama" in t for t in tips({"ram_percent": 10, "disk_percent": 95}, []))


def test_no_tips_when_healthy():
    assert tips({"ram_percent": 40, "disk_percent": 40}, []) == []