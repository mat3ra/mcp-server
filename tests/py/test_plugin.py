import json
from pathlib import Path

REPOSITORY_PATH = Path(__file__).parents[2]
PLUGIN_MANIFEST_PATH = REPOSITORY_PATH / ".claude-plugin" / "plugin.json"
ANTIGRAVITY_MANIFEST_PATH = REPOSITORY_PATH / ".antigravity-plugin" / "plugin.json"
ANTIGRAVITY_SERVERS_PATH = REPOSITORY_PATH / "mcp_config.json"
ANTIGRAVITY_HOOKS_PATH = REPOSITORY_PATH / "hooks.json"
GEMINI_MANIFEST_PATH = REPOSITORY_PATH / "gemini-extension.json"
SERVERS_PATH = REPOSITORY_PATH / ".mcp.json"
# The tool the plugin's hook asks about before a client runs it.
ASKED_TOOL_NAME = "jobs_submit"


def test_hook_matches_the_tool_of_the_plugin_server():
    """
    The hook that asks before a job is submitted names the tool as Claude Code names it for this plugin.
    """
    manifest = json.loads(PLUGIN_MANIFEST_PATH.read_text())
    (server_name,) = json.loads(SERVERS_PATH.read_text())["mcpServers"]
    hooks = json.loads((REPOSITORY_PATH / manifest["hooks"]).read_text())

    # The name is built from the plugin, its server and the tool; a hook that names another never runs.
    (hook,) = hooks["hooks"]["PreToolUse"]
    assert hook["matcher"] == f"mcp__plugin_{manifest['name']}_{server_name}__{ASKED_TOOL_NAME}"


def test_antigravity_server_and_hook_match_hosted_server():
    """
    Antigravity connects to the same hosted server as .mcp.json and its hook matches the eager submit tool.
    """
    manifest = json.loads(ANTIGRAVITY_MANIFEST_PATH.read_text())
    canonical_servers = json.loads(SERVERS_PATH.read_text())["mcpServers"]
    (server_name,) = canonical_servers
    antigravity_servers = json.loads(ANTIGRAVITY_SERVERS_PATH.read_text())["mcpServers"]

    assert list(antigravity_servers) == [server_name]
    assert antigravity_servers[server_name]["url"] == canonical_servers[server_name]["url"]
    assert antigravity_servers[server_name]["tools"][ASKED_TOOL_NAME]["eager"] is True

    hooks = json.loads(ANTIGRAVITY_HOOKS_PATH.read_text())
    (hook_group,) = hooks.values()
    (hook,) = hook_group["PreToolUse"]
    assert hook["matcher"] == f"mcp_{manifest['name']}_{server_name}_{ASKED_TOOL_NAME}"


def test_gemini_extension_matches_hosted_server():
    """
    The Gemini CLI extension connects to the same hosted server as .mcp.json without running a local process.
    """
    canonical_servers = json.loads(SERVERS_PATH.read_text())["mcpServers"]
    (server_name,) = canonical_servers
    gemini_manifest = json.loads(GEMINI_MANIFEST_PATH.read_text())
    gemini_servers = gemini_manifest["mcpServers"]

    assert list(gemini_servers) == [server_name]
    assert gemini_servers[server_name]["httpUrl"] == canonical_servers[server_name]["url"]


def test_all_plugin_manifests_share_name_and_version():
    """
    The Claude, Antigravity, and Gemini CLI manifests declare the same plugin name and version.
    """
    manifests = [
        json.loads(path.read_text()) for path in (PLUGIN_MANIFEST_PATH, ANTIGRAVITY_MANIFEST_PATH, GEMINI_MANIFEST_PATH)
    ]
    assert len({manifest["name"] for manifest in manifests}) == 1
    assert len({manifest["version"] for manifest in manifests}) == 1
