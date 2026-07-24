from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_there_are_workflows_to_check():
    names = {p.name for p in WORKFLOWS.glob("*.yml")}
    assert {"release.yml", "test.yml"} <= names, f"missing workflows: {names}"


def test_release_runs_only_on_tags_and_the_gate_never_does():
    # Releasing must not depend on the test gate passing, and the gate must not
    # fire on a tag. A tag push matches `on.push.tags` filters only; a `branches`
    # filter on push is what keeps the gate off tags.
    release = (WORKFLOWS / "release.yml").read_text()
    check = (WORKFLOWS / "test.yml").read_text()
    assert 'tags: ["v*"]' in release
    assert "pull_request" not in release
    assert "branches" not in release
    assert "pull_request" in check
    assert 'branches: ["**"]' in check
    # Key-shaped match: prose in comments may well say "tags".
    assert not any(
        line.strip().startswith("tags:") for line in check.splitlines()
    )


def test_release_may_write_releases():
    # Without contents: write the publish step dies at the very end of the run,
    # leaving a tag with no release behind it.
    release = (WORKFLOWS / "release.yml").read_text()
    assert "contents: write" in release
