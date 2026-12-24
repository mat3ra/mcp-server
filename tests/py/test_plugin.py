import json
import shlex
import subprocess
from pathlib import Path

import pytest

REPOSITORY_PATH = Path(__file__).parents[2]
CLAUDE_MANIFEST_PATH = REPOSITORY_PATH / ".claude-plugin" / "plugin.json"
MARKETPLACE_PATH = REPOSITORY_PATH / ".claude-plugin" / "marketplace.json"
# Antigravity reads its plugin from one folder: the manifest, the server list, the hook and the icon.
ANTIGRAVITY_PLUGIN_PATH = REPOSITORY_PATH / "plugins" / "antigravity"
ANTIGRAVITY_MANIFEST_PATH = ANTIGRAVITY_PLUGIN_PATH / "plugin.json"
ANTIGRAVITY_SERVERS_PATH = ANTIGRAVITY_PLUGIN_PATH / "mcp_config.json"
ANTIGRAVITY_HOOKS_PATH = ANTIGRAVITY_PLUGIN_PATH / "hooks.json"
CURSOR_MARKETPLACE_PATH = REPOSITORY_PATH / ".cursor-plugin" / "marketplace.json"
CURSOR_PLUGIN_PATH = REPOSITORY_PATH / "plugins" / "cursor"
CURSOR_MANIFEST_PATH = CURSOR_PLUGIN_PATH / ".cursor-plugin" / "plugin.json"
GROK_MARKETPLACE_PATH = REPOSITORY_PATH / ".grok-plugin" / "marketplace.json"
# Grok finds the server list and the hook by their names in the plugin's folder; the manifest names neither.
GROK_PLUGIN_PATH = REPOSITORY_PATH / "plugins" / "grok"
GROK_MANIFEST_PATH = GROK_PLUGIN_PATH / "plugin.json"
GROK_SERVERS_PATH = GROK_PLUGIN_PATH / ".mcp.json"
GROK_HOOKS_PATH = GROK_PLUGIN_PATH / "hooks" / "hooks.json"
SERVERS_PATH = REPOSITORY_PATH / ".mcp.json"
# The tool the plugin's hook asks about before a client runs it.
ASKED_TOOL_NAME = "jobs_submit"
# What the Antigravity manifest repeats from the Claude one, which is where each is defined.
ANTIGRAVITY_SHARED_FIELD_NAMES = ("name", "displayName", "version", "description", "homepage", "repository", "license")
ANTIGRAVITY_SHARED_AUTHOR_FIELD_NAMES = ("name", "email")
# What the Cursor and Grok manifests repeat from the Claude one.
SHARED_FIELD_NAMES = ("name", "version", "description", "homepage", "repository", "license")


def read_hook_output(hook_entry: dict) -> dict:
    """
    The JSON a hook entry's only command prints, which is what the client reads as the hook's answer.
    """
    (hook,) = hook_entry["hooks"]
    program, output = shlex.split(hook["command"])
    assert program == "echo"
    return json.loads(output)


def test_hook_matches_the_tool_of_the_plugin_server():
    """
    The hook that asks before a job is submitted names the tool as Claude Code names it for this plugin.
    """
    manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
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


def test_antigravity_manifest_repeats_the_claude_manifest():
    """
    What the Antigravity manifest shares with the Claude one is the same in both, and its icon is a copy.
    """
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    antigravity_manifest = json.loads(ANTIGRAVITY_MANIFEST_PATH.read_text())

    for field_name in ANTIGRAVITY_SHARED_FIELD_NAMES:
        assert antigravity_manifest[field_name] == claude_manifest[field_name], field_name
    for field_name in ANTIGRAVITY_SHARED_AUTHOR_FIELD_NAMES:
        assert antigravity_manifest["author"][field_name] == claude_manifest["author"][field_name], field_name
    # Antigravity refuses to install a plugin with a link that leaves its folder, so the folder holds a copy.
    antigravity_icon_path = ANTIGRAVITY_PLUGIN_PATH / antigravity_manifest["logo"]
    assert not antigravity_icon_path.is_symlink()
    assert antigravity_icon_path.read_bytes() == (REPOSITORY_PATH / claude_manifest["icon"]).read_bytes()


def test_antigravity_hook_gives_the_reason_of_the_claude_hook():
    """
    Both hooks ask before a job is submitted, and tell the user the same reason.
    """
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    claude_hooks = json.loads((REPOSITORY_PATH / claude_manifest["hooks"]).read_text())
    (claude_hook_entry,) = claude_hooks["hooks"]["PreToolUse"]
    (antigravity_hook_group,) = json.loads(ANTIGRAVITY_HOOKS_PATH.read_text()).values()
    (antigravity_hook_entry,) = antigravity_hook_group["PreToolUse"]

    claude_reason = read_hook_output(claude_hook_entry)["hookSpecificOutput"]["permissionDecisionReason"]
    assert read_hook_output(antigravity_hook_entry)["reason"] == claude_reason


def test_codex_plugin_uses_the_shared_marketplace_server_and_icon():
    marketplace = json.loads(MARKETPLACE_PATH.read_text())
    entry = next(plugin for plugin in marketplace["plugins"] if plugin["name"] == "mat3ra")
    root = REPOSITORY_PATH / entry["source"]
    codex = json.loads((root / ".codex-plugin" / "plugin.json").read_text())
    claude = json.loads(CLAUDE_MANIFEST_PATH.read_text())

    assert codex["name"] == entry["name"] == claude["name"]
    assert (root / codex["mcpServers"]).samefile(SERVERS_PATH)
    for field in ("logo", "composerIcon"):
        assert (root / codex["interface"][field]).samefile(REPOSITORY_PATH / claude["icon"])


def read_claude_hook_reason() -> str:
    """
    The reason the Claude hook gives for its question, which the hooks of the other clients repeat.
    """
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    (hook_entry,) = json.loads((REPOSITORY_PATH / claude_manifest["hooks"]).read_text())["hooks"]["PreToolUse"]
    return read_hook_output(hook_entry)["hookSpecificOutput"]["permissionDecisionReason"]


def run_cursor_hook(tool_name: str, tool_input: str = "{}") -> str:
    """
    What the Cursor hook prints when Cursor is about to run a tool: it gets the call as JSON on its standard input.
    """
    manifest = json.loads(CURSOR_MANIFEST_PATH.read_text())
    (hook,) = json.loads((CURSOR_PLUGIN_PATH / manifest["hooks"]).read_text())["hooks"]["beforeMCPExecution"]
    call = json.dumps({"tool_name": tool_name, "tool_input": tool_input, "mcp_server_name": "platform"})
    completed = subprocess.run(["sh", "-c", hook["command"]], input=call, capture_output=True, text=True, check=True)
    return completed.stdout


@pytest.mark.parametrize("manifest_path", [CURSOR_MANIFEST_PATH, GROK_MANIFEST_PATH])
def test_cursor_and_grok_manifests_repeat_the_claude_manifest(manifest_path):
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    manifest = json.loads(manifest_path.read_text())

    for field_name in SHARED_FIELD_NAMES:
        assert manifest[field_name] == claude_manifest[field_name], field_name
    for field_name in ("name", "email"):
        assert manifest["author"][field_name] == claude_manifest["author"][field_name], field_name


@pytest.mark.parametrize(
    "marketplace_path, plugin_path, manifest_path",
    [
        (CURSOR_MARKETPLACE_PATH, CURSOR_PLUGIN_PATH, CURSOR_MANIFEST_PATH),
        (GROK_MARKETPLACE_PATH, GROK_PLUGIN_PATH, GROK_MANIFEST_PATH),
    ],
)
def test_cursor_and_grok_marketplaces_list_their_plugin(marketplace_path, plugin_path, manifest_path):
    (entry,) = json.loads(marketplace_path.read_text())["plugins"]
    manifest = json.loads(manifest_path.read_text())

    assert (REPOSITORY_PATH / entry["source"]).samefile(plugin_path)
    assert entry["name"] == manifest["name"]
    assert entry.get("description", manifest["description"]) == manifest["description"]


def test_cursor_and_grok_connect_to_the_hosted_server():
    (canonical_server,) = json.loads(SERVERS_PATH.read_text())["mcpServers"].values()
    cursor_manifest = json.loads(CURSOR_MANIFEST_PATH.read_text())
    cursor_servers_path = CURSOR_PLUGIN_PATH / cursor_manifest["mcpServers"]
    (cursor_server,) = json.loads(cursor_servers_path.read_text())["mcpServers"].values()
    (grok_server,) = json.loads(GROK_SERVERS_PATH.read_text())["mcpServers"].values()

    assert cursor_server["url"] == grok_server["url"] == canonical_server["url"]
    assert cursor_server["auth"]["CLIENT_ID"] == "cursor"
    assert grok_server["oauth"]["clientId"] == "grok"
    # The platform registers one redirect address for Grok, so its port has to be the same every time.
    assert grok_server["oauth"]["callbackPort"] == 8789


def test_cursor_icon_is_a_copy():
    logo_path = CURSOR_PLUGIN_PATH / json.loads(CURSOR_MANIFEST_PATH.read_text())["logo"]
    icon_path = REPOSITORY_PATH / json.loads(CLAUDE_MANIFEST_PATH.read_text())["icon"]

    assert not logo_path.is_symlink()
    assert logo_path.read_bytes() == icon_path.read_bytes()


def test_cursor_hook_asks_before_a_job_is_submitted():
    assert json.loads(run_cursor_hook(ASKED_TOOL_NAME)) == {
        "permission": "ask",
        "user_message": read_claude_hook_reason(),
    }


@pytest.mark.parametrize(
    "tool_name, tool_input",
    [("jobs_get", "{}"), ("search_examples", json.dumps({"tool_name": ASKED_TOOL_NAME}))],
)
def test_cursor_hook_leaves_other_tools_to_cursor(tool_name, tool_input):
    """
    An answer of any kind would decide for the user, so for other tools the hook prints nothing.
    """
    assert run_cursor_hook(tool_name, tool_input) == ""


def test_grok_hook_asks_before_a_job_is_submitted():
    (server_name,) = json.loads(GROK_SERVERS_PATH.read_text())["mcpServers"]
    (hook_entry,) = json.loads(GROK_HOOKS_PATH.read_text())["hooks"]["PreToolUse"]
    answer = read_hook_output(hook_entry)["hookSpecificOutput"]

    # Grok names a tool by its server and the tool, without the plugin.
    assert hook_entry["matcher"] == f"{server_name}__{ASKED_TOOL_NAME}"
    assert answer["permissionDecision"] == "ask"
    assert answer["permissionDecisionReason"] == read_claude_hook_reason()
