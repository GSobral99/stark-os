def test_scan_detects_md5():
    assert scan("h = hashlib.md5(pw.encode())")


def test_scan_detects_os_system():
    assert scan("os.system(cmd)")


def test_scan_detects_path_concat():
    assert scan('open("/uploads/" + filename).read()')


def test_scan_ignores_safe_open():
    assert scan('open("config.txt").read()') == []