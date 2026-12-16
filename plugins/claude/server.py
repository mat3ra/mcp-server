"""
Starts the Mat3ra MCP server over stdio, from the mat3ra-mcp-server package that uv.lock pins.
"""

import runpy

runpy.run_module("mat3ra.mcp_server", run_name="__main__")
