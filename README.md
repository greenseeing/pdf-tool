# pdf-tool

Interactive wizard CLI for everyday PDF manipulation — encrypt, decrypt, split, merge, rotate, compress, inspect, OCR, watermark, edit metadata, repair, convert — aimed at terminal-curious users on macOS and Linux.

![wizard menu](docs/screenshot.png)

## Install

```bash
curl -fsSL https://github.com/greenseeing/pdf-tool/releases/latest/download/install.sh | sh
```

The installer figures out the rest: it detects your OS and package manager
(Homebrew, apt, dnf, pacman), installs the core system dependencies
(`ghostscript`, `poppler`, `img2pdf`) only if they're missing, then installs
`pdf-tool` itself with `uv` (falling back to `pipx` when `uv` is absent,
bootstrapping `uv` when neither is installed). It installs the newest published
release (falling back to the newest tag, then to the `main` branch), never a
pre-release, and does nothing if you're already up to date. It never elevates
privileges: anything that would need `sudo` is printed for you to run yourself
rather than executed silently.

Preview exactly what it would do without changing anything:

```bash
curl -fsSL https://github.com/greenseeing/pdf-tool/releases/latest/download/install.sh | sh -s -- --dry-run
```

<details>
<summary>Prefer to install by hand?</summary>

```bash
# macOS
brew install ghostscript poppler img2pdf && uv tool install git+https://github.com/greenseeing/pdf-tool.git

# Debian/Ubuntu
sudo apt-get install -y ghostscript poppler-utils img2pdf && uv tool install git+https://github.com/greenseeing/pdf-tool.git
```

`pipx install git+…` works anywhere `uv tool install` does.
</details>

## Uninstall

`pdf-tool` writes no config, cache, or data files, so removing the package is the
whole job:

```bash
uv tool uninstall pdf-tool    # or: pipx uninstall pdf-tool
```

Not sure which one installed it?

```bash
uv tool list      # look for pdf-tool
pipx list
```

The system dependencies are shared with other software, so the installer never
removes them. Drop whichever you no longer want:

```bash
# macOS
brew uninstall ghostscript poppler img2pdf

# Debian/Ubuntu
sudo apt-get remove ghostscript poppler-utils img2pdf
```

Two leftovers, if they apply to you. `pdf-tool completion …` only *prints* a
script, so if you wired it into your shell you added that line yourself — remove
it from your `~/.bashrc`, `~/.zshrc`, or fish config. And if the installer
bootstrapped `uv` because you had neither `uv` nor `pipx`, `uv` is still at
`~/.local/bin/uv`.

## Usage

```bash
pdf-tool                # launch the wizard
pdf-tool update         # update to the latest release
pdf-tool completion bash  # print a shell completion script (bash|zsh|fish)
pdf-tool --version      # show version
pdf-tool --debug        # show raw backend output and tracebacks
```

The wizard presents a menu of operations, prompts for what it needs, and exits. No subcommands, no flags to memorize.

Operations whose required backends are missing appear greyed-out with install hints.

## System dependencies

| Operation | Needs | Install |
|---|---|---|
| Compress | Ghostscript | `brew install ghostscript` |
| Convert (Office ↔ PDF) | LibreOffice | `brew install libreoffice` |
| Convert (PDF → images) | poppler | `brew install poppler` |
| Convert (PDF → text) | poppler | `brew install poppler` |
| Convert (images → PDF) | img2pdf | `brew install img2pdf` |
| OCR | ocrmypdf | `brew install ocrmypdf` |

Encrypt, decrypt, split, merge, rotate, inspect, watermark, metadata, and repair need only `pikepdf` (installed automatically with the package).

Compress runs Ghostscript with `-dSAFER`. **Ghostscript 9.50 or newer is recommended** — older releases have weaker sandboxing even with `-dSAFER`, and the Wizard warns at startup when it detects an older version.

## Development

```bash
uv sync --dev           # create venv, install runtime + dev deps
uv run pytest           # run tests
uv run pdf-tool         # run from source
make reinstall          # rebuild + reinstall the tool (clears uv cache)
```

## License

MIT
