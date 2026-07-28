#!/bin/sh
# pdf-tool installer.

REPO="git+https://github.com/greenseeing/pdf-tool.git"
OWNER_REPO="greenseeing/pdf-tool"
API="https://api.github.com/repos/$OWNER_REPO"

DRY_RUN=0
[ "$1" = "--dry-run" ] && DRY_RUN=1

PENDING=0
plan() {
    kind="$1"
    payload="$2"
    case "$kind" in
        MANUAL|ERROR) PENDING=1 ;;
    esac

    if [ "$DRY_RUN" -eq 1 ]; then
        # Machine-readable plan (the tested contract).
        echo "$kind $payload"
        return
    fi

    # Human-facing execution.
    case "$kind" in
        SKIP)   echo "  ✓ $payload already installed" ;;
        MANUAL) echo "  ⚠ run this yourself:  $payload" ;;
        ERROR)  echo "  ✗ $payload" ;;
        RUN)
            echo "  → $payload"
            eval "$payload"
            rc=$?
            if [ "$rc" -ne 0 ]; then
                echo "  ✗ command failed (exit $rc): $payload"
                PENDING=1
            fi
            ;;
    esac
}

# Probe binary that proves a dep is installed.
probe_binary() {
    case "$1" in
        ghostscript) echo gs ;;
        poppler)     echo pdftoppm ;;
        img2pdf)     echo img2pdf ;;
    esac
}

# Package name for a dep under a given package manager.
pkg_name() {
    # $1 = manager, $2 = dep
    case "$1:$2" in
        *:ghostscript)        echo ghostscript ;;
        *:img2pdf)            echo img2pdf ;;
        apt-get:poppler|dnf:poppler) echo poppler-utils ;;
        *:poppler)            echo poppler ;;
    esac
}

# Base install command for a manager (packages appended by caller).
install_cmd() {
    case "$1" in
        brew)    echo "brew install" ;;
        apt-get) echo "apt-get install -y" ;;
        dnf)     echo "dnf install -y" ;;
        pacman)  echo "pacman -S --noconfirm" ;;
    esac
}

# --- system dependencies ---------------------------------------------------
MISSING=""
for dep in ghostscript poppler img2pdf; do
    if command -v "$(probe_binary "$dep")" >/dev/null 2>&1; then
        plan SKIP "$dep"
    else
        MISSING="$MISSING $dep"
    fi
done

if [ -n "$MISSING" ]; then
    # Select a package manager.
    MANAGER=""
    if [ "$(uname)" = "Darwin" ]; then
        command -v brew >/dev/null 2>&1 && MANAGER=brew
    else
        for m in apt-get dnf pacman brew; do
            if command -v "$m" >/dev/null 2>&1; then
                MANAGER="$m"
                break
            fi
        done
    fi

    if [ -n "$MANAGER" ]; then
        pkgs=""
        for dep in $MISSING; do
            pkgs="$pkgs $(pkg_name "$MANAGER" "$dep")"
        done
        cmd="$(install_cmd "$MANAGER")$pkgs"

        # brew never needs (and refuses) root; native managers need it.
        if [ "$MANAGER" = brew ]; then
            if [ "$(id -u)" -eq 0 ]; then
                plan ERROR "Homebrew refuses to run as root; re-run as a normal user."
            else
                plan RUN "$cmd"
            fi
        elif [ "$(id -u)" -eq 0 ]; then
            plan RUN "$cmd"
        else
            plan MANUAL "sudo $cmd"
        fi
    else
        plan MANUAL "install these with your package manager:$MISSING"
    fi
fi

# --- resolve which version to install --------------------------------------
# The ref to install, or empty (→ main HEAD) when nothing usable is published
# or the API is unreachable. Pure-builtin JSON scrape so the script needs
# nothing on PATH but a shell and curl.

# First string value of key $2 in the JSON $1. Fails when the key is absent.
_scrape() {
    key="\"$2\""         # quoted separately: a bare $2 would match as a glob
    case "$1" in
        *"$key"*) ;;
        *) return 1 ;;
    esac
    v="${1#*"$key"}"     # drop up to the first occurrence of the key
    v="${v#*:}"          # drop up to the colon
    v="${v#*\"}"         # drop up to the opening quote of the value
    v="${v%%\"*}"        # keep up to the closing quote
    printf '%s' "$v"
}

# Strict allowlist before the ref is ever interpolated into an install command
# that plan() hands to `eval`: v?X.Y.Z, exactly three segments of digits. This
# rejects every shell metacharacter, and it rejects a pre-release suffix — the
# tags API has no notion of "prerelease", so an -rc tag is merely the newest tag
# and would otherwise be served to every user as the latest version. Anything
# else falls back to the no-ref main path rather than being re-parsed as shell.
#
# scripts/release.sh applies the same rule to the version it cuts; the two are
# pinned together by tests/install/test_install_sh.py.
_valid_ref() {
    bare="${1#v}"
    [ "${#bare}" -le 32 ] || return 1
    case "$bare" in
        *[!0-9.]*) return 1 ;;   # digits and dots alone
        .* | *.)   return 1 ;;   # no leading or trailing dot
        *..*)      return 1 ;;   # no empty segment
        *.*.*.*)   return 1 ;;   # no fourth segment
        *.*.*)     return 0 ;;   # exactly three
        *)         return 1 ;;
    esac
}

resolve_ref() {
    command -v curl >/dev/null 2>&1 || return 0

    # GitHub defines /releases/latest as the most recent non-prerelease,
    # non-draft release, so it cannot hand back a draft or an rc. `tag_name`
    # precedes the free-text `body` in the payload, so the first match is the
    # real key and release notes cannot forge an earlier one.
    if body="$(curl -fsSL "$API/releases/latest" 2>/dev/null)"; then
        if ref="$(_scrape "$body" tag_name)" && _valid_ref "$ref"; then
            printf '%s\n' "$ref"
            return 0
        fi
    fi

    # No release object published yet: fall back to the tags array. GitHub
    # returns it newest-first in practice — and that
    # ordering is observed, not a documented API guarantee. Correct only while
    # every release tags a fresh HEAD, which is why this is the fallback.
    if body="$(curl -fsSL "$API/tags" 2>/dev/null)"; then
        if ref="$(_scrape "$body" name)" && _valid_ref "$ref"; then
            printf '%s\n' "$ref"
            return 0
        fi
    fi
    return 0
}

REF="$(resolve_ref)"
if [ -n "$REF" ]; then
    TARGET="$REPO@$REF"
else
    TARGET="$REPO"
fi

# Already on the target release? Nothing to do.
SKIP_INSTALL=0
if [ -n "$REF" ] && command -v pdf-tool >/dev/null 2>&1; then
    CURRENT="$(pdf-tool --version 2>/dev/null)"
    CURRENT="${CURRENT##* }"   # last field: "pdf-tool 0.1.0" -> "0.1.0"
    if [ "$CURRENT" = "${REF#v}" ]; then
        plan SKIP "pdf-tool $REF"
        SKIP_INSTALL=1
    fi
fi

# --- install the tool ------------------------------------------------------
# Nearest existing ancestor of an absolute path (the path itself when it
# exists) — the directory mkdir -p would need to write into.
_nearest() {
    n="$1"
    while [ ! -e "$n" ]; do
        case "$n" in
            /*/*) n="${n%/*}" ;;
            *)    n=/; break ;;
        esac
    done
    printf '%s' "$n"
}

if [ "$SKIP_INSTALL" -eq 0 ]; then
    # pipx and uv crash with a Python traceback when these user-local dirs are
    # not writable — typically root-owned leftovers from an old `sudo pip` or
    # `sudo pipx`. Probe the nearest existing ancestor so a dir that does not
    # exist yet is judged by whether it could be created.
    UNWRITABLE=""
    case "${HOME:-}" in
        /*)
            # A relative XDG override is invalid per the Base Directory spec:
            # ignore it and check the default instead of walking a relative
            # path (which never exists) all the way to "/".
            state="${XDG_STATE_HOME:-}"
            case "$state" in /*) ;; *) state="$HOME/.local/state" ;; esac
            data="${XDG_DATA_HOME:-}"
            case "$data" in /*) ;; *) data="$HOME/.local/share" ;; esac

            for d in "$state" "$data" "$HOME/.local/bin"; do
                a="$(_nearest "$d")"
                # "/" means the walk found nothing real to blame; it is never
                # a legitimate chown target, so stand aside and let the
                # installer fail on its own terms.
                [ "$a" = / ] && continue
                if [ ! -w "$a" ]; then
                    # Single-quoted so the remedy survives pasting even when
                    # a path contains spaces.
                    case " $UNWRITABLE " in
                        *" '$a' "*) ;;
                        *) UNWRITABLE="$UNWRITABLE '$a'" ;;
                    esac
                fi
            done
            ;;
    esac

    if [ -n "$UNWRITABLE" ]; then
        plan ERROR "not writable by you (root-owned by an old sudo install?):$UNWRITABLE"
        plan MANUAL "sudo chown -R $(id -un):$UNWRITABLE"
    elif command -v uv >/dev/null 2>&1; then
        plan RUN "uv tool install --force $TARGET"
    elif command -v pipx >/dev/null 2>&1; then
        plan RUN "pipx install --force $TARGET"
    else
        plan RUN "curl -LsSf https://astral.sh/uv/install.sh | sh"
        # The uv installer drops the binary in ~/.local/bin, not yet on PATH.
        plan RUN 'export PATH="$HOME/.local/bin:$PATH"'
        plan RUN "uv tool install --force $TARGET"
    fi
fi

if [ "$DRY_RUN" -eq 0 ]; then
    if [ "$PENDING" -eq 0 ]; then
        echo "Done. Run 'pdf-tool' to start."
    else
        echo "Some steps above need your attention; re-run when they're done."
    fi
fi

exit "$PENDING"
