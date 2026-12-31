# Lumina Agent Skills

[README](../README.md) | [AI agents guide](../docs/guide/ai-agents.md)

Skills teach an AI agent how to use Lumina well: which size and shape to pick, when to look at a preview, how to print the result, and what to warn about. They use the open [Agent Skills](https://agentskills.io) format.

| Skill | Teaches |
| :--- | :--- |
| [lithophane](lithophane/SKILL.md) | Photo to STL: photos, sizes, shapes, contrast, batches and common mistakes |
| [lithophane-lamp](lithophane-lamp/SKILL.md) | Cylinder lampshades, curved panels, tea-light bases and nightlight clips |
| [lithophane-printing](lithophane-printing/SKILL.md) | Slicer settings, presets and what went wrong with a print |
| [spiral-betty](spiral-betty/SKILL.md) | One-line spiral drawings for paper, engraving or a round lithophane |

## Install

In Claude Code:

```text
/plugin marketplace add AtaCanYmc/lumina
/plugin install lumina@lumina
```

For another agent, copy the four folders into its skills folder, for example `.claude/skills/` in a project.

The skills run the `lumina` command, version 1.4.0 or later: `pipx install lumina-tools`. Moving the crop, brightness, contrast, filament matching, captions, outlines, loops and 3MF need a version after 1.4.0. They work without the MCP server and use its tools when they are there.

## Change a Skill

`tests/test_skills.py` checks the format, the links, and every `lumina` command against the real command line. Run it after an edit:

```bash
pytest tests/test_skills.py -q
```
