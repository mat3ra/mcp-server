from mat3ra.api_client.mcp import CREATE, DELETE, READ, UPDATE
from mcp.types import ToolAnnotations

# What MCP clients are told of a tool, by what it does. A client may run a read-only tool without asking; "destructive"
# is MCP's word for a tool that can change or lose what exists, which creating does not. No tool is "open world": each
# acts on the user's Mat3ra account or reads the examples, and none reaches the web or anyone else.
ANNOTATIONS_BY_OPERATION_TYPE = {
    CREATE: ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False),
    READ: ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False),
    UPDATE: ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False),
    DELETE: ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False),
}
# Signing in saves a login on the user's machine: not read-only, and nothing on the platform changes.
SIGN_IN_ANNOTATIONS = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
