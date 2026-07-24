from pdf_tool import updater


class _Completed:
    def __init__(self, returncode: int) -> None:
        self.returncode = returncode


def test_run_aborts_when_download_fails():
    assert updater.run(fetch=lambda url: None) == 1


def test_run_fetches_installer_from_github():
    seen = {}

    def fetch(url: str) -> bytes:
        seen["url"] = url
        return b"echo hi\n"

    updater.run(fetch=fetch)
    assert seen["url"] == updater.INSTALLER_URL
    assert "raw.githubusercontent.com/greenseeing/pdf-tool" in seen["url"]
    assert seen["url"].endswith("/main/install.sh")


def test_run_executes_fetched_script(monkeypatch):
    script = b"echo verified\n"
    captured = {}

    def fake_run(args, **kw):
        captured["args"] = args
        captured["input"] = kw.get("input")
        return _Completed(0)

    monkeypatch.setattr(updater.subprocess, "run", fake_run)
    assert updater.run(fetch=lambda url: script) == 0
    assert captured["args"][:2] == ["sh", "-s"]
    assert captured["input"] == script


def test_run_returns_installer_exit_code(monkeypatch):
    monkeypatch.setattr(updater.subprocess, "run", lambda *a, **kw: _Completed(3))
    assert updater.run(fetch=lambda url: b"exit 3\n") == 3
