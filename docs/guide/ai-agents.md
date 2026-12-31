---
title: Make lithophanes with an AI agent (MCP)
description: Connect Claude or another AI agent to Lumina over MCP. The agent inspects your photo, shows a lit preview and saves a 3D-printable STL on your computer.
---

# AI Agents

Lumina includes a server for the [Model Context Protocol](https://modelcontextprotocol.io) (MCP). An agent that supports MCP, such as Claude, can then make lithophanes for you. Ask for something like:

> Turn beach.jpg into a heart lithophane, 10 cm wide. Show me a preview first.

The agent checks the photo, shows how the print would look with a lamp behind it, and saves the STL next to your photos.

## Connect an Agent

Replace `/Users/you/Pictures` with the folder that holds your photos. These examples use [uv](https://docs.astral.sh/uv/), which downloads Lumina the first time.

For Claude Code, run:

```bash
claude mcp add lumina -- uvx --from "lumina-tools[mcp]" lumina mcp /Users/you/Pictures
```

For Claude Desktop and most other clients, add this to the MCP configuration file and restart the app:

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

## What the Agent Can Do

| Tool | Result |
| :--- | :--- |
| `inspect_photo` | Size, brightness and advice on settings |
| `preview_lithophane` | A picture of the lithophane with a simulated lamp behind it |
| `create_lithophane` | An STL: rectangle, circle, heart, curved panel or cylinder |
| `create_spiral_betty` | A PNG drawn as one spiral line |
| `create_tealight_base` | An STL base for a cylinder lampshade |
| `create_nightlight_clip` | An STL clip that holds a panel in front of a nightlight |
| `create_viewer_page` | An HTML file that shows an STL in 3D |

The [MCP reference](../MCP.md) lists every parameter.

## Files and Privacy

- **Only the folders you name.** The agent cannot read or write anywhere else through Lumina, and links that lead outside are refused. You can name several folders.
- **No silent replacing.** An existing file stays unless the agent asks for it to be replaced. It can only write STL, PNG and HTML files.
- **No surprise sizes.** An STL above 250 MB needs an extra permission.
- **Lumina works on your computer.** It uploads nothing itself. The preview picture and the measurements go to your agent, and so to the company that runs its model.

Most clients also ask you before a tool writes a file.
