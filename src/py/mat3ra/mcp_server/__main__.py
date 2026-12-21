import sys

from mat3ra.api_client.mcp import get_tools

from . import examples, resources  # noqa: F401
from .credentials import credential_source
from .server import app

TRANSPORT_BY_MODE = {"stdio": "stdio", "http": "streamable-http"}

for tool in get_tools(credential_source.get_api_client):
    app.add_tool(tool)
credential_source.register_tools(app)
credential_source.register_routes(app)
mode = sys.argv[1] if len(sys.argv) > 1 else "stdio"
app.run(transport=TRANSPORT_BY_MODE[mode])
