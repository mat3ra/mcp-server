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
# What the Antigravity manifest repeats from the Claude one, which is where each is defined.
ANTIGRAVITY_SHARED_FIELD_NAMES = ("name", "displayName", "version", "description", "homepage", "repository", "license")
ANTIGRAVITY_SHARED_AUTHOR_FIELD_NAMES = ("name", "email")
GEMINI_SHARED_FIELD_NAMES = ("name", "version", "description")
HOOK_COMMAND_PREFIX = "echo '"
HOOK_COMMAND_SUFFIX = "'"


def read_hook_output(hook_entry: dict) -> dict:
    """
    The JSON a hook entry's only command prints, which is what the client reads as the hook's answer.
    """
    (hook,) = hook_entry["hooks"]
    command = hook["command"]
    assert command.startswith(HOOK_COMMAND_PREFIX) and command.endswith(HOOK_COMMAND_SUFFIX)
    return json.loads(command[len(HOOK_COMMAND_PREFIX) : -len(HOOK_COMMAND_SUFFIX)])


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


def test_antigravity_manifest_repeats_the_claude_manifest():
    """
    What the Antigravity manifest shares with the Claude one is the same in both, icon included.
    """
    claude_manifest = json.loads(PLUGIN_MANIFEST_PATH.read_text())
    antigravity_manifest = json.loads(ANTIGRAVITY_MANIFEST_PATH.read_text())

    for field_name in ANTIGRAVITY_SHARED_FIELD_NAMES:
        assert antigravity_manifest[field_name] == claude_manifest[field_name], field_name
    for field_name in ANTIGRAVITY_SHARED_AUTHOR_FIELD_NAMES:
        assert antigravity_manifest["author"][field_name] == claude_manifest["author"][field_name], field_name
    assert (REPOSITORY_PATH / antigravity_manifest["logo"]) == (REPOSITORY_PATH / claude_manifest["icon"])


def test_gemini_manifest_repeats_the_claude_manifest():
    """
    What the Gemini CLI manifest shares with the Claude one is the same in both.
    """
    claude_manifest = json.loads(PLUGIN_MANIFEST_PATH.read_text())
    gemini_manifest = json.loads(GEMINI_MANIFEST_PATH.read_text())

    for field_name in GEMINI_SHARED_FIELD_NAMES:
        assert gemini_manifest[field_name] == claude_manifest[field_name], field_name


def test_antigravity_hook_gives_the_reason_of_the_claude_hook():
    """
    Both hooks ask before a job is submitted, and tell the user the same reason.
    """
    claude_manifest = json.loads(PLUGIN_MANIFEST_PATH.read_text())
    claude_hooks = json.loads((REPOSITORY_PATH / claude_manifest["hooks"]).read_text())
    (claude_hook_entry,) = claude_hooks["hooks"]["PreToolUse"]
    (antigravity_hook_group,) = json.loads(ANTIGRAVITY_HOOKS_PATH.read_text()).values()
    (antigravity_hook_entry,) = antigravity_hook_group["PreToolUse"]

    claude_reason = read_hook_output(claude_hook_entry)["hookSpecificOutput"]["permissionDecisionReason"]
    assert read_hook_output(antigravity_hook_entry)["reason"] == claude_reason
