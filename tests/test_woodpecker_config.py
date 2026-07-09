import re
from pathlib import Path

import pytest

CONFIGS = sorted((Path(__file__).resolve().parents[1] / ".woodpecker").glob("*.yml"))

# Woodpecker substitutes ${NAME} itself, over the raw file and before YAML is
# parsed — so this applies inside comments too. A brace-wrapped token that is
# not a plain variable name aborts the whole pipeline with "unable to parse
# variable name", and because no workflow ever starts, nothing reports a
# failing step. Silent, so pin it.
SUBSTITUTION = re.compile(r"\$\{([^}]*)\}")
VARIABLE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def test_there_are_workflows_to_check():
    assert CONFIGS, "no .woodpecker/*.yml found"


@pytest.mark.parametrize("config", CONFIGS, ids=lambda p: p.name)
def test_every_braced_token_is_a_usable_variable_name(config):
    for lineno, line in enumerate(config.read_text().splitlines(), 1):
        for token in SUBSTITUTION.findall(line):
            assert VARIABLE_NAME.match(token), (
                f"{config.name}:{lineno} has ${{{token}}}, which Woodpecker "
                f"cannot parse as a variable name"
            )


def test_release_runs_only_on_tags_and_the_gate_never_does():
    # Releasing must not depend on the test gate passing, and the gate must not
    # fire on a tag.
    workflows = CONFIGS[0].parent
    release = (workflows / "release.yml").read_text()
    check = (workflows / "test.yml").read_text()
    assert "event: tag" in release
    assert "refs/tags/v*" in release
    assert "event: [push, pull_request]" in check
    assert "event: tag" not in check
