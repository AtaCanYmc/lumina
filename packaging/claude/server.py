"""Starts Lumina's MCP server. Claude Desktop passes the folders the user chose."""

import sys

from lumina.cli import cli

cli(["mcp", *sys.argv[1:]])
