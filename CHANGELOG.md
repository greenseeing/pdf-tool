# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and the project adheres to
[Semantic Versioning](https://semver.org/).

## [0.2.5] - 2026-12-14

### Security

- `pillow` 12.2.0 → 13.0.0 (56 advisories: CVE-2026-54058, CVE-2026-54059,
  CVE-2026-54060, CVE-2026-55379, CVE-2026-55380, CVE-2026-55798,
  CVE-2026-59197–CVE-2026-59200, CVE-2026-59203–CVE-2026-59205,
  CVE-2026-96636–CVE-2026-96644, CVE-2026-96778, CVE-2026-112390–CVE-2026-112406,
  CVE-2026-112891–CVE-2026-112902, CVE-2026-114501, CVE-2026-128066,
  CVE-2026-128067, GHSA-78g4-xqwv-q3g8).
- `lxml` 6.1.1 → 6.2.1 (GHSA-23p9-v872-36p9, GHSA-59qx-3jjv-x996,
  GHSA-27mw-m39x-fm32).
- `markdown-it-py` 4.2.0 → 4.3.0 (quadratic-time parsing DoS fixes).

### Changed

- Updated locked Python dependencies (`pikepdf` 10.7.1 → 10.18.4, `pytest`
  9.0.3 → 9.2.0, and transitive packages).
- Updated `typer` 0.25.1 → 0.29.3 (vendors Click, adopts Pydantic parameter
  validation, and updates help metavar formatting).
- Updated dev dependency `ruff` 0.15.20 → 0.17.7. Ruff 0.16 enlarged its
  default rule set (59 → 413 rules); the code now passes the new defaults.
- Pinned `hatchling>=1.33` in `pyproject.toml`, GitHub Actions
  (`actions/checkout`, `softprops/action-gh-release`) to full commit SHAs, and
  the CI `python:3.12-slim` container digest and `uv==0.13.15` (with
  `uv sync --locked --dev`).

## [0.2.4] - 2026-08-18

### Fixed

- `pdf-tool update` reports the HTTP status code when the installer download
  fails (e.g. `HTTP 429` from GitHub's rate limiting) instead of a generic
  "Could not download the installer" message.
- The installer aborts when it cannot resolve the latest release instead of
  silently installing an unpinned `main` HEAD.

### Changed

- `pdf-tool update` and the README one-liner fetch `install.sh` from the
  latest release's assets instead of `raw.githubusercontent.com`, which GitHub
  rate-limits per IP for unauthenticated fetches; releases now ship
  `install.sh` as an asset.
- The installer resolves the latest version from the `/releases/latest`
  redirect instead of the GitHub API, whose unauthenticated 60-per-hour budget
  is shared by everything on the same IP. The tags-API fallback is gone with
  it.

## [0.2.3] - 2026-07-28

### Fixed

- `install.sh` (and therefore `pdf-tool update`) checks that the user-local
  directories the installer writes to (`~/.local/state`, `~/.local/share`,
  `~/.local/bin`, honouring `XDG_STATE_HOME`/`XDG_DATA_HOME`) are writable
  before running `uv`/`pipx`. When one is not — typically root-owned leftovers
  from an old `sudo pip`/`sudo pipx` — the script now prints a single
  `sudo chown -R` remedy to run instead of letting the installer die with a
  Python traceback.
- A failed install step reports the command's exit code
  (`✗ command failed (exit N): …`), not just the command.
- README: the installer prefers `uv` and falls back to `pipx`, not the other
  way around; the root claim now matches behaviour (the script never elevates
  privileges, but run *as* root it installs system packages directly).

## [0.2.2] - 2026-07-24

No functional changes to pdf-tool itself — this release moves where it lives.

### Changed

- pdf-tool is now hosted at [github.com/greenseeing/pdf-tool](https://github.com/greenseeing/pdf-tool);
  Codeberg's July 2026 Terms of Use disallow projects mostly written with
  generative-AI tools, so the repo, releases, and CI moved. The test and
  release pipelines are now GitHub Actions workflows; releases stay tag-only,
  with notes cut from this file by `scripts/changelog-notes.sh` as before.
- `install.sh` and `pdf-tool update` resolve the version to install from the
  GitHub API (same release-then-tags-then-main ladder, same `vX.Y.Z` allowlist).
  Existing installs upgrade normally while the Codeberg repo still answers: its
  final commit carries this installer, which already points at GitHub. An
  install that misses that window just re-runs the one-liner from the README.

## [0.2.1] - 2026-07-09

### Added
- Woodpecker CI: lint and the unit suite run on every push and pull request, and
  a `v*` tag publishes a Codeberg release object whose notes are this file's
  section for that version.
- `scripts/changelog-notes.sh` prints one version's CHANGELOG section.
- README documents how to uninstall.

### Fixed
- `install.sh` resolves the version to install from `/releases/latest`, falling
  back to the tags API when no release object exists. The tags array is ordered
  by commit date rather than by version and has no notion of a pre-release, so a
  `v0.3.0-rc1` tag would have been served to every user as the latest version.
  The ref allowlist now accepts `vX.Y.Z` alone, and `scripts/release.sh` refuses
  to cut a pre-release tag or a version with no CHANGELOG section.
- A brace-wrapped ellipsis inside a `.woodpecker/` comment aborted the whole
  pipeline before any workflow started — Woodpecker resolves those over the raw
  file, comments included. Nothing ran and nothing reported a failure.

## [0.2.0] - 2026-06-16

### Added
- New Transform Operations: Remove pages, Reorder pages, and Page numbers
  (with a Bates style in Advanced).
- Encrypt Advanced options: encryption strength (AES-256/128/40-bit RC4) and
  per-permission flags (print, copy, modify, annotate).
- Inspect now also reports file size, PDF version, first-page dimensions with
  a derived label (e.g. "A4 portrait"), and text-layer presence.
- Encrypted inputs prompt for a password inline instead of aborting, across the
  page-targeting Operations.
- Batch mode extended to Rotate, Decrypt, Watermark, OCR, and Metadata strip.
- Progress spinners on slow Operations and live per-file status in Batch.
- Output ergonomics: pre-flight recap, a closing summary panel, and a
  page-count echo after the input is chosen.
- Post-run conveniences (open/reveal output, copy path) and a
  `pdf-tool completion [bash|zsh|fish]` subcommand.
- Errors now show the suggested next step, with install hints localized to the
  detected package manager (apt/dnf/pacman/brew).

### Fixed
- pikepdf/OS errors are translated to friendly messages at the Backend
  boundary; `--debug` still shows the full traceback.
- Subprocess Backends write output atomically (no partial file on failure).
- Friendly "timed out" message; Merge/Split carry forward the highest source
  PDF version.
- Page ranges are bound-checked before expansion (no OOM on `1-2000000000`).
- Empty Encrypt passwords are rejected; Metadata Edit can clear a field and
  Strip purges the trailer `/ID` and XMP.
- Decrypt detects an already-unencrypted PDF; Watermark sizes/positions per
  page; `ensure_unique` names dotted directory outputs correctly.
- Convert runs in an isolated temp dir so LibreOffice cannot clobber a
  same-stem file; drag-and-drop paths (`file://`, escaped spaces) resolve, and
  existing destinations prompt before overwriting.
- The version is single-sourced across `pyproject`, `__init__`, and the tag.

### Security
- Ghostscript runs with `-dSAFER`, with a startup version probe.
- LibreOffice runs in a throwaway profile with macros disabled.
- `install.sh` validates the release-ref format before use.

### Changed
- UI polish: accented menu group headers, clearer unavailable rows, and
  consistent sentence-case prompt copy.

## [0.1.0] - 2026-06-04

### Added
- `pdf-tool update` — re-runs the installer to update to the latest release.
- Tag-based distribution: the installer now installs the newest tagged release
  (falling back to `main` HEAD when no tag exists yet) and skips reinstalling
  when already on the latest version.
- Distinct owner/user passwords for encryption.
- Tag-based release flow (push a version tag) and a `make release VERSION=X.Y.Z`
  helper.

[0.2.5]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.5
[0.2.4]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.4
[0.2.3]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.3
[0.2.2]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.2
[0.2.1]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.1
[0.2.0]: https://github.com/greenseeing/pdf-tool/releases/tag/v0.2.0
