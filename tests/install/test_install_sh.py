import os
import shutil
import subprocess
from pathlib import Path

import pytest

ALL_DEPS = ("gs", "pdftoppm", "img2pdf")
REPO = "git+https://github.com/greenseeing/pdf-tool.git"
RELEASE_SH = Path(__file__).resolve().parents[2] / "scripts" / "release.sh"


def test_installs_tool_with_uv_when_deps_present(run_install):
    result = run_install(
        os_name="Darwin", present=("uv", *ALL_DEPS)
    )
    runs = result.of_kind("RUN")
    assert any(
        "uv tool install" in cmd
        and "git+https://github.com/greenseeing/pdf-tool.git" in cmd
        for cmd in runs
    ), result.stdout


def test_falls_back_to_pipx_when_no_uv(run_install):
    result = run_install(present=("pipx", *ALL_DEPS))
    runs = result.of_kind("RUN")
    assert any("pipx install" in cmd and REPO in cmd for cmd in runs), result.stdout
    assert not any("uv tool install" in cmd for cmd in runs), result.stdout


def test_present_deps_are_skipped(run_install):
    result = run_install(present=("uv", *ALL_DEPS))
    skipped = result.of_kind("SKIP")
    assert set(skipped) == {"ghostscript", "poppler", "img2pdf"}, result.stdout


def test_macos_brew_installs_missing_deps(run_install):
    result = run_install(os_name="Darwin", present=("brew", "uv"))
    runs = result.of_kind("RUN")
    assert "brew install ghostscript poppler img2pdf" in runs, result.stdout


def test_linux_apt_needs_root_so_prints_manual(run_install):
    result = run_install(os_name="Linux", uid=1000, present=("apt-get", "uv"))
    manual = result.of_kind("MANUAL")
    assert "sudo apt-get install -y ghostscript poppler-utils img2pdf" in manual, (
        result.stdout
    )
    # nothing auto-runs the system install when elevation is needed
    assert not any("apt-get install" in cmd for cmd in result.of_kind("RUN")), (
        result.stdout
    )


def test_linux_dnf_manual_command(run_install):
    result = run_install(os_name="Linux", uid=1000, present=("dnf", "uv"))
    assert "sudo dnf install -y ghostscript poppler-utils img2pdf" in result.of_kind(
        "MANUAL"
    ), result.stdout


def test_linux_pacman_keeps_poppler_name(run_install):
    result = run_install(os_name="Linux", uid=1000, present=("pacman", "uv"))
    assert (
        "sudo pacman -S --noconfirm ghostscript poppler img2pdf"
        in result.of_kind("MANUAL")
    ), result.stdout


def test_linux_root_runs_without_sudo(run_install):
    result = run_install(os_name="Linux", uid=0, present=("apt-get", "uv"))
    assert "apt-get install -y ghostscript poppler-utils img2pdf" in result.of_kind(
        "RUN"
    ), result.stdout
    assert result.of_kind("MANUAL") == [], result.stdout


def test_brew_as_root_is_an_error(run_install):
    result = run_install(os_name="Darwin", uid=0, present=("brew", "uv"))
    errors = result.of_kind("ERROR")
    assert any("root" in msg.lower() for msg in errors), result.stdout
    assert not any("brew install" in cmd for cmd in result.of_kind("RUN")), (
        result.stdout
    )


def test_no_package_manager_prints_manual_guidance(run_install):
    result = run_install(os_name="Linux", uid=1000, present=("uv",))
    manual = result.of_kind("MANUAL")
    assert any(
        "ghostscript" in m and "poppler" in m and "img2pdf" in m for m in manual
    ), result.stdout


def test_exit_zero_when_fully_automatable(run_install):
    result = run_install(os_name="Darwin", present=("uv", *ALL_DEPS))
    assert result.returncode == 0, result.stdout


def test_nonzero_exit_when_action_remains(run_install):
    result = run_install(os_name="Linux", uid=1000, present=("apt-get", "uv"))
    assert result.returncode != 0, result.stdout


def test_real_run_executes_the_install(run_install):
    # All deps present; the only step is the tool install, served by a stub uv
    # that exits 0. A non-dry run must actually invoke it and succeed.
    result = run_install(
        os_name="Darwin", present=("uv", *ALL_DEPS), dry_run=False
    )
    assert result.returncode == 0, result.stdout
    assert "uv tool install" in result.stdout, result.stdout
    # Real-run output is human-facing, not the machine plan format.
    assert "RUN " not in result.stdout, result.stdout


def test_failed_install_reports_exit_code(run_install):
    # The only step is the tool install, served by a stub uv that fails. The
    # failure must surface the child's exit code, not just the command.
    result = run_install(
        os_name="Darwin",
        present=("uv", *ALL_DEPS),
        stub_bodies={"uv": "exit 7"},
        dry_run=False,
    )
    assert result.returncode == 1, result.stdout
    assert "command failed (exit 7): uv tool install" in result.stdout, result.stdout


@pytest.mark.skipif(os.geteuid() == 0, reason="test -w is always true for root")
def test_unwritable_state_dir_yields_chown_remedy_not_a_run(run_install, tmp_path):
    # run_install fabricates HOME at tmp_path/"home" with no XDG vars in env,
    # so the installer's state-dir default resolves to this exact path.
    state = tmp_path / "home" / ".local" / "state"
    state.mkdir(parents=True)
    state.chmod(0o500)
    try:
        result = run_install(os_name="Darwin", present=("uv", *ALL_DEPS))
    finally:
        state.chmod(0o755)
    # The stubbed `id` answers "501" to any flags, so assert shape, not user.
    assert any(
        "sudo chown -R" in m and str(state) in m for m in result.of_kind("MANUAL")
    ), result.stdout
    assert not any("tool install" in c for c in result.of_kind("RUN")), result.stdout
    assert result.returncode == 1, result.stdout


@pytest.mark.skipif(os.geteuid() == 0, reason="test -w is always true for root")
def test_unwritable_dot_local_is_reported_once_via_ancestor_walk(run_install, tmp_path):
    # None of the checked dirs exist; every check walks up to ~/.local, which
    # must be named once in the remedy, not three times.
    dot_local = tmp_path / "home" / ".local"
    dot_local.mkdir()
    dot_local.chmod(0o500)
    try:
        result = run_install(os_name="Darwin", present=("uv", *ALL_DEPS))
    finally:
        dot_local.chmod(0o755)
    manual = result.of_kind("MANUAL")
    assert len(manual) == 1, result.stdout
    assert manual[0].count(str(dot_local)) == 1, result.stdout


@pytest.mark.skipif(os.geteuid() == 0, reason="test -w is always true for root")
def test_relative_xdg_override_is_ignored_not_walked_to_root(run_install, tmp_path):
    # A relative XDG path is invalid per the Base Directory spec; the default
    # under $HOME must be checked instead of walking the bogus value to "/".
    state = tmp_path / "home" / ".local" / "state"
    state.mkdir(parents=True)
    state.chmod(0o500)
    try:
        result = run_install(
            os_name="Darwin",
            present=("uv", *ALL_DEPS),
            extra_env={"XDG_STATE_HOME": "relative-state-dir"},
        )
    finally:
        state.chmod(0o755)
    manual = result.of_kind("MANUAL")
    assert any(str(state) in m for m in manual), result.stdout
    assert not any("'/'" in m for m in manual), result.stdout


@pytest.mark.skipif(os.geteuid() == 0, reason="test -w is always true for root")
def test_unresolvable_home_never_offers_root_to_chown(run_install):
    # A HOME whose only existing ancestor is "/" is indeterminate, not
    # root-owned damage: the preflight must stand aside — never suggest
    # chowning "/" — and let the installer fail on its own terms.
    result = run_install(
        os_name="Darwin",
        present=("uv", *ALL_DEPS),
        extra_env={"HOME": "/nonexistent-pdf-tool-home"},
    )
    assert result.of_kind("MANUAL") == [], result.stdout
    assert any("tool install" in c for c in result.of_kind("RUN")), result.stdout


@pytest.mark.skipif(os.geteuid() == 0, reason="test -w is always true for root")
def test_remedy_quotes_paths_containing_spaces(run_install, tmp_path):
    # The chown remedy is meant to be pasted; a spaced path must survive
    # word splitting.
    home = tmp_path / "John Doe"
    state = home / ".local" / "state"
    state.mkdir(parents=True)
    state.chmod(0o500)
    try:
        result = run_install(
            os_name="Darwin",
            present=("uv", *ALL_DEPS),
            extra_env={"HOME": str(home)},
        )
    finally:
        state.chmod(0o755)
    assert any(f"'{state}'" in m for m in result.of_kind("MANUAL")), result.stdout


def test_bootstraps_uv_when_no_installer_present(run_install):
    result = run_install(present=ALL_DEPS)
    runs = result.of_kind("RUN")
    assert any("astral.sh/uv/install.sh" in cmd for cmd in runs), result.stdout
    assert any("uv tool install" in cmd and REPO in cmd for cmd in runs), result.stdout


def test_installs_latest_release_tag_when_one_exists(run_install):
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(_redirect("v0.1.0"))},
    )
    runs = result.of_kind("RUN")
    assert any(f"uv tool install --force {REPO}@v0.1.0" == cmd for cmd in runs), (
        result.stdout
    )


def test_metacharacter_tag_is_refused_and_aborts(run_install):
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(_redirect("v0.1.0; rm -rf ~"))},
    )
    # The hostile tag must never be interpolated into the install command.
    assert not any("rm -rf" in cmd for cmd in result.of_kind("RUN")), result.stdout
    assert _install_target(result) is None, result.stdout
    assert result.returncode == 1, result.stdout


def test_aborts_when_no_release_can_be_resolved(run_install):
    # curl succeeds but returns no redirect (e.g. no release published).
    # Installing an unpinned main HEAD silently is worse than failing loudly.
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": "exit 0"},
    )
    assert _install_target(result) is None, result.stdout
    assert result.of_kind("ERROR"), result.stdout
    assert result.returncode == 1, result.stdout


def test_aborts_when_the_release_endpoint_is_unavailable(run_install):
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(None)},
    )
    assert _install_target(result) is None, result.stdout
    assert result.returncode == 1, result.stdout


def test_skips_install_when_already_on_latest_release(run_install):
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", "pdf-tool", *ALL_DEPS),
        stub_bodies={
            "curl": _curl(_redirect("v0.1.0")),
            "pdf-tool": 'echo "pdf-tool 0.1.0"',
        },
    )
    assert "pdf-tool v0.1.0" in result.of_kind("SKIP"), result.stdout
    assert not any("tool install" in cmd for cmd in result.of_kind("RUN")), (
        result.stdout
    )


def _redirect(tag: str) -> str:
    return f"https://github.com/greenseeing/pdf-tool/releases/tag/{tag}"


def _curl(redirect: str | None) -> str:
    """A curl stub for the /releases/latest redirect probe.

    `None` means the request fails (curl is invoked with -f, and 22 is curl's
    own exit code for an HTTP error response).
    """
    arm = f"printf '%s' '{redirect}'" if redirect is not None else "exit 22"
    return (
        'case "$*" in\n'
        f"  *releases/latest*) {arm} ;;\n"
        "  *) exit 22 ;;\n"
        "esac"
    )


def _install_target(result) -> str | None:
    for cmd in result.of_kind("RUN"):
        if "tool install" in cmd:
            return cmd
    return None


def test_prerelease_tag_is_refused(run_install):
    # GitHub's /releases/latest excludes prereleases, but the allowlist must
    # still refuse one rather than serve it as latest.
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(_redirect("v0.3.0-rc1"))},
    )
    assert _install_target(result) is None, result.stdout
    assert result.returncode == 1, result.stdout


# The resolved ref is interpolated into a command that plan() hands to `eval`.
# The allowlist is the only thing standing between a hostile tag and code
# execution on the user's machine.
HOSTILE = [
    "v1.2.3; >$HOME/pwned",
    "v1.2.3 && >$HOME/pwned",
    "v$(>$HOME/pwned)",
    "v`>$HOME/pwned`",
    "v1.2.3|sh",
    "v1.2.3\t;id",
    "v*",
    "v../../etc/passwd",
    "v1.2.3$IFS;id",
]


@pytest.mark.parametrize("tag", HOSTILE)
def test_hostile_tag_never_reaches_the_install_command(run_install, tag):
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(_redirect(tag))},
    )
    assert _install_target(result) is None, result.stdout
    assert result.returncode == 1, result.stdout
    for payload in result.of_kind("RUN"):
        assert "pwned" not in payload, payload
        assert ";" not in payload and "`" not in payload, payload


def test_hostile_tag_is_not_executed_on_a_real_run(run_install):
    # dry-run only echoes the plan; a real run evals it. Prove the eval path is
    # safe too, not just the printed plan.
    result = run_install(
        os_name="Darwin",
        present=("uv", "curl", *ALL_DEPS),
        stub_bodies={"curl": _curl(_redirect("v1.2.3; echo INJECTED"))},
        dry_run=False,
    )
    assert result.returncode == 1, result.stdout
    assert "INJECTED" not in result.stdout, result.stdout


# install.sh refuses to *install* a ref it does not recognise; release.sh must
# refuse to *cut* one. The two validators live in separate files (install.sh is
# curl-piped and cannot source anything), so pin them to the same answer — a
# version release.sh accepts but install.sh rejects would ship a tag that
# silently serves `main` to everyone.
NOT_A_VERSION = [
    "0.3.0-rc1",
    "1.2",
    "1.2.3.4",
    "1.2.3.",
    "0..0",
    "..",
    "1.2.3;id",
    "1.2.3 && id",
    "$(id)",
    "1.2.3|sh",
]


@pytest.mark.parametrize("version", NOT_A_VERSION)
def test_release_refuses_every_version_the_installer_would_refuse(version, tmp_path):
    # cwd is an empty tmp dir, and the version guard runs before anything that
    # touches git or the working tree, so nothing can be mutated here.
    result = subprocess.run(
        [shutil.which("sh"), str(RELEASE_SH), version],
        check=False,
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0, result.stdout
    assert "version must look like" in result.stderr, result.stderr
