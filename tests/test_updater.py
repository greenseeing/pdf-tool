import io
import urllib.error

from pdf_tool import updater


class _Completed:
    def __init__(self, returncode: int) -> None:
        self.returncode = returncode


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        updater.INSTALLER_URL, code, "rate limited", hdrs=None, fp=io.BytesIO()
    )


def _raise(exc: Exception):
    def fetch(url: str) -> bytes:
        raise exc

    return fetch


def test_run_aborts_when_download_fails():
    assert updater.run(fetch=_raise(urllib.error.URLError("unreachable"))) == 1


def test_run_reports_the_http_status_code(capsys):
    assert updater.run(fetch=_raise(_http_error(429))) == 1
    assert "HTTP 429" in capsys.readouterr().out


def test_run_fetches_installer_from_release_assets():
    seen = {}

    def fetch(url: str) -> bytes:
        seen["url"] = url
        return b"echo hi\n"

    updater.run(fetch=fetch)
    assert seen["url"] == updater.INSTALLER_URL
    assert "github.com/greenseeing/pdf-tool" in seen["url"]
    assert seen["url"].endswith("/releases/latest/download/install.sh")
    assert "raw.githubusercontent.com" not in seen["url"]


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
