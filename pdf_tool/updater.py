import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable

from rich.console import Console

from pdf_tool import __version__

_console = Console()

# The installer is fetched from the default branch and piped straight into a
# shell — the same curl-pipe path as the install one-liner. It re-resolves the
# newest tag via the Codeberg tags API on every run.
INSTALLER_URL = "https://codeberg.org/greenseer/pdf-tool/raw/branch/main/install.sh"


def _http_get(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310
            return resp.read()
    except (urllib.error.URLError, OSError):
        return None


def _run_installer(script: bytes) -> int:
    result = subprocess.run(["sh", "-s"], input=script)
    return result.returncode


def run(fetch: Callable[[str], bytes | None] = _http_get) -> int:
    """Download the latest installer and run it.

    Fails closed: if the download fails, nothing is executed.
    """
    _console.print(f"Updating pdf-tool (current v{__version__})…")
    script = fetch(INSTALLER_URL)
    if script is None:
        _console.print(
            "[red]Could not download the installer from Codeberg.[/red]"
        )
        return 1

    returncode = _run_installer(script)
    if returncode != 0:
        _console.print(f"[red]Update failed (exit {returncode}).[/red]")
    return returncode
