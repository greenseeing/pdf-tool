import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "changelog-notes.sh"
CHANGELOG = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
SH = shutil.which("sh")

SAMPLE = """\
# Changelog

Preamble prose that must never appear in release notes.

## [0.2.0] - 2026-06-16

### Added
- A thing.

### Fixed
- Another thing.

## [0.1.0] - 2026-06-04

### Added
- The first thing.

[0.2.0]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.0
"""


@pytest.fixture
def changelog(tmp_path) -> Path:
    path = tmp_path / "CHANGELOG.md"
    path.write_text(SAMPLE)
    return path


def run(version: str, changelog: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [SH, str(SCRIPT), version, str(changelog)],
        check=False,
        capture_output=True,
        text=True,
    )


def test_extracts_only_the_requested_section(changelog):
    result = run("v0.2.0", changelog)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "### Added\n- A thing.\n\n### Fixed\n- Another thing.\n"


def test_heading_and_preamble_are_excluded(changelog):
    out = run("v0.2.0", changelog).stdout
    assert "## [0.2.0]" not in out
    assert "Preamble" not in out


def test_stops_before_the_next_version(changelog):
    out = run("v0.2.0", changelog).stdout
    assert "The first thing." not in out
    assert "0.1.0" not in out


def test_last_section_stops_before_the_link_definitions(changelog):
    # The oldest section runs to EOF unless the reference-link block ends it.
    out = run("v0.1.0", changelog).stdout
    assert out == "### Added\n- The first thing.\n"
    assert "https://" not in out


def test_leading_v_is_optional(changelog):
    assert run("0.2.0", changelog).stdout == run("v0.2.0", changelog).stdout


def test_unknown_version_fails_loudly(changelog):
    result = run("v9.9.9", changelog)
    assert result.returncode != 0
    assert "9.9.9" in result.stderr
    assert result.stdout == ""


def test_bracketed_content_lines_survive(tmp_path):
    # Only a reference-link definition ends a section. A content line that
    # merely starts with '[' — a callout, a footnote — must not truncate the
    # notes, and truncating them silently would ship a wrong release body.
    path = tmp_path / "CHANGELOG.md"
    path.write_text(
        "# Changelog\n\n"
        "## [0.3.0] - 2026-07-09\n\n"
        "### Added\n"
        "[Note] a bracketed line that is real content.\n"
        "- A bullet after it.\n\n"
        "## [0.2.0] - 2026-06-16\n\n"
        "### Added\n- Old.\n\n"
        "[0.3.0]: https://example.org/tag/v0.3.0\n"
    )
    result = run("0.3.0", path)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "### Added\n[Note] a bracketed line that is real content.\n- A bullet after it.\n"
    )


def test_missing_changelog_file_fails_with_our_message(tmp_path):
    result = run("0.3.0", tmp_path / "nope.md")
    assert result.returncode != 0
    assert "nope.md" in result.stderr
    assert "awk" not in result.stderr.lower()


def test_the_real_changelog_has_notes_for_the_current_release():
    from pdf_tool import __version__

    result = run(f"v{__version__}", CHANGELOG)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip(), "release notes for the shipped version are empty"
