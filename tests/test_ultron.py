from agents.ultron import find_path, scan, render


def test_find_path():
    assert find_path("review vulnerable.py please") == "vulnerable.py"
    assert find_path("explain what SQL injection is") is None


def test_scan_detects_eval():
    assert any("eval" in msg for _, msg in scan("x = eval(input())"))


def test_scan_detects_secret():
    assert scan('API_KEY = "abc123"')


def test_scan_clean_code():
    assert scan("print('hello')") == []


def test_scan_detects_md5():
    assert scan("h = hashlib.md5(pw.encode())")


def test_scan_detects_os_system():
    assert scan("os.system(cmd)")


def test_scan_detects_path_concat():
    assert scan('open("/uploads/" + filename).read()')


def test_scan_ignores_safe_open():
    assert scan('open("config.txt").read()') == []

def test_render_focus_filters_other_issues():
    issues = [
        {"severity": "HIGH", "line": 1, "issue": "SQL injection", "fix": "x"},
        {"severity": "HIGH", "line": 2, "issue": "Use of eval()", "fix": "y"},
    ]
    out = render(issues, 2, focus=("sql",))
    assert "line 1" in out and "line 2" not in out