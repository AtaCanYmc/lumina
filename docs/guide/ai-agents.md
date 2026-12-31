---
title: Make lithophanes with an AI agent
description: Add Lumina to Claude Desktop with one file, or to another AI agent with skills or MCP. The agent checks a lit preview and saves a printable STL.
---

# AI Agents

An AI agent such as Claude can make lithophanes for you with Lumina. Ask for something like:

> Turn beach.jpg into a heart lithophane, 10 cm wide. Show me a preview first.

The agent checks the photo, shows how the print would look with a lamp behind it, and saves the STL next to your photos.

## Add Lumina to Claude Desktop

1. Download [Lumina.mcpb](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina.mcpb).
2. Open the file with Claude Desktop, and choose **Install**. If nothing happens, open **Settings > Extensions** in Claude and drag the file there.
3. Choose the folders that hold your photos. Claude can only read and write there through Lumina.

You need no Python and no command line. The first start downloads about 100 MB of Python packages, so it can take a minute. To update, download and open the newest file.

## Other Agents

There are two ways to connect an agent, and they work well together:

| | Skills | MCP server |
| :--- | :--- | :--- |
| What it is | Instructions on how to use Lumina well | Tools that the agent calls |
| Works in | Agents that can run commands, such as Claude Code | Any MCP client |
| File access | Whatever you allow the agent | Only the folders you name |

### Add the Skills

The skills teach an agent to choose sizes and shapes, look at a preview before it makes the STL, build a lamp, pick slicer settings and draw a Spiral Betty. They run the `lumina` command, version 1.4.0 or later:

```bash
pipx install lumina-tools
```

Then, in Claude Code:

```text
/plugin marketplace add AtaCanYmc/lumina
/plugin install lumina@lumina
```

Other agents that read `SKILL.md` files can use the same skills. Copy the folders from [skills/](https://github.com/AtaCanYmc/lumina/tree/main/skills) into the agent's skills folder.

### Connect over MCP

Lumina includes a server for the [Model Context Protocol](https://modelcontextprotocol.io).

Replace `/Users/you/Pictures` with the folder that holds your photos. These examples use [uv](https://docs.astral.sh/uv/), which downloads Lumina the first time.

For Claude Code, run:

```bash
claude mcp add lumina -- uvx --from "lumina-tools[mcp]" lumina mcp /Users/you/Pictures
```

For most other clients, add this to the MCP configuration file and restart the app:

```json
{
  "mcpServers": {
    "lumina": {
      "command": "uvx",
      "args": ["--from", "lumina-tools[mcp]", "lumina", "mcp", "/Users/you/Pictures"]
    }
  }
}
```

If you installed Lumina with `pip install "lumina-tools[mcp]"`, the command is `lumina` and the arguments are `mcp` and the folder. Use `lumina-tools[mcp,heic]` for HEIC photos from an iPhone.

## Tools

| Tool | Result |
| :--- | :--- |
| `inspect_photo` | Size, brightness and advice on settings |
| `preview_lithophane` | A picture of the lithophane with a simulated lamp behind it |
| `create_lithophane` | An STL or 3MF model: rectangle, circle, heart, curved panel or cylinder |
| `preview_color_lithophane`, `create_color_lithophane` | The same in [color](color.md), for printers with four filaments |
| `create_spiral_betty` | A PNG drawn as one spiral line |
| `create_tealight_base` | A base for a cylinder lampshade |
| `create_nightlight_clip` | A clip that holds a panel in front of a nightlight |
| `create_viewer_page` | An HTML file that shows an STL in 3D |

The [MCP reference](../MCP.md) lists every parameter.

## Files and Privacy

This applies to the extension and the MCP server. With the skills, the agent runs commands under its own permissions, and photos it looks at also go to the company that runs its model.

- **Only the folders you name.** The agent cannot read or write anywhere else through Lumina, and links that lead outside are refused. You can name several folders.
- **No silent replacing.** An existing file stays unless the agent asks for it to be replaced. It can only write STL, 3MF, PNG and HTML files.
- **No surprise sizes.** An STL above 250 MB needs an extra permission.
- **Lumina works on your computer.** It uploads nothing itself. The preview picture and the measurements go to your agent, and so to the company that runs its model.

Most clients also ask you before a tool writes a file.
