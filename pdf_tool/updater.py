import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable

from rich.console import Console

from pdf_tool import __version__

_console = Console()

# The installer is fetched from the latest release's assets and piped straight
# into a shell — the same curl-pipe path as the install one-liner. Release
# assets are used instead of raw.githubusercontent.com because GitHub
# rate-limits unauthenticated raw fetches per IP.
INSTALLER_URL = "https://github.com/greenseeing/pdf-tool/releases/latest/download/install.sh"


def _http_get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310
        return resp.read()


def _run_installer(script: bytes) -> int:
    result = subprocess.run(["sh", "-s"], input=script)
    return result.returncode


def run(fetch: Callable[[str], bytes] = _http_get) -> int:
    """Download the latest installer and run it; fails closed on download failure."""
    _console.print(f"Updating pdf-tool (current v{__version__})…")
    try:
        script = fetch(INSTALLER_URL)
    except urllib.error.HTTPError as e:
        _console.print(
            f"[red]Could not download the installer: HTTP {e.code} from {INSTALLER_URL}[/red]"
        )
        return 1
    except (urllib.error.URLError, OSError) as e:
        _console.print(f"[red]Could not download the installer: {e}[/red]")
        return 1

    returncode = _run_installer(script)
    if returncode != 0:
        _console.print(f"[red]Update failed (exit {returncode}).[/red]")
    return returncode
