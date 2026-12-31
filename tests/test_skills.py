"""Keeps the agent skills in skills/ in step with the command line."""

import json
import re
import shlex
from pathlib import Path

import click
import pytest

from lumina import __version__
from lumina.cli import cli

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))
PAGES = sorted((ROOT / "skills").rglob("*.md"))


def page_id(path):
    return path.relative_to(ROOT / "skills").as_posix()


def lumina_commands(text):
    for block in re.findall(r"```bash\n(.*?)```", text, re.S):
        for line in block.splitlines():
            if line.strip().startswith("lumina "):
                yield line.strip()


@pytest.mark.parametrize("path", SKILLS, ids=page_id)
def test_front_matter(path):
    _, header, body = path.read_text("utf-8").split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in header.splitlines())
    assert fields["name"] == path.parent.name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fields["name"])
    # Limit of the Agent Skills format. A colon and space would break the YAML.
    assert 100 < len(fields["description"]) <= 1024
    assert ": " not in fields["description"]
    assert len(body.splitlines()) < 500


@pytest.mark.parametrize("path", PAGES, ids=page_id)
def test_commands_exist(path, monkeypatch):
    # The example files do not exist.
    monkeypatch.setattr(click.Path, "convert", lambda self, value, *_: value)
    for line in lumina_commands(path.read_text("utf-8")):
        name, *args = shlex.split(line)[1:]
        if args != ["--help"]:
            cli.commands[name].make_context(name, args)


@pytest.mark.parametrize("path", PAGES, ids=page_id)
def test_mentioned_options_exist(path):
    known = {
        option
        for command in cli.commands.values()
        for param in command.params
        for option in param.opts + param.secondary_opts
    } | {"--help", "--from"}
    text = path.read_text("utf-8")
    assert set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", text)) <= known


def test_option_table_shows_the_real_defaults():
    text = (ROOT / "skills/lithophane/references/options.md").read_text("utf-8")
    params = {p.opts[0]: p for p in cli.commands["flat"].params}
    rows = re.findall(r"^\| `(--[a-z-]+)`.*? \| ([\d.]+) \|", text, re.M)
    assert len(rows) >= 5
    for option, default in rows:
        assert float(default) == params[option].default, option


def test_every_skill_is_listed():
    listing = (ROOT / "skills/README.md").read_text("utf-8")
    for path in SKILLS:
        assert f"({page_id(path)})" in listing


def test_plugin_version_matches_the_package():
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
    assert plugin["version"] == __version__
