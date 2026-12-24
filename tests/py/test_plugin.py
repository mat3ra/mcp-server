import json
import shlex
from pathlib import Path

REPOSITORY_PATH = Path(__file__).parents[2]
CLAUDE_MANIFEST_PATH = REPOSITORY_PATH / ".claude-plugin" / "plugin.json"
MARKETPLACE_PATH = REPOSITORY_PATH / ".claude-plugin" / "marketplace.json"
# Antigravity reads its plugin from one folder: the manifest, the server list, the hook and the icon.
ANTIGRAVITY_PLUGIN_PATH = REPOSITORY_PATH / "plugins" / "antigravity"
ANTIGRAVITY_MANIFEST_PATH = ANTIGRAVITY_PLUGIN_PATH / "plugin.json"
ANTIGRAVITY_SERVERS_PATH = ANTIGRAVITY_PLUGIN_PATH / "mcp_config.json"
ANTIGRAVITY_HOOKS_PATH = ANTIGRAVITY_PLUGIN_PATH / "hooks.json"
COPILOT_MANIFEST_PATH = REPOSITORY_PATH / ".github" / "plugin" / "plugin.json"
SERVERS_PATH = REPOSITORY_PATH / ".mcp.json"
# The tool the plugin's hook asks about before a client runs it.
ASKED_TOOL_NAME = "jobs_submit"
# What the Copilot manifest repeats from the Claude one, which is where each is defined.
COPILOT_SHARED_FIELD_NAMES = ("name", "version", "description", "author", "homepage", "repository", "license")
# What the Antigravity manifest repeats from the Claude one, which is where each is defined.
ANTIGRAVITY_SHARED_FIELD_NAMES = ("name", "displayName", "version", "description", "homepage", "repository", "license")
ANTIGRAVITY_SHARED_AUTHOR_FIELD_NAMES = ("name", "email")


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


def test_copilot_manifest_repeats_the_claude_manifest():
    """
    What the Copilot manifest shares with the Claude one is the same in both, and it uses the shared server.
    """
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    copilot_manifest = json.loads(COPILOT_MANIFEST_PATH.read_text())

    for field_name in COPILOT_SHARED_FIELD_NAMES:
        assert copilot_manifest[field_name] == claude_manifest[field_name], field_name
    assert (REPOSITORY_PATH / copilot_manifest["mcpServers"]).samefile(SERVERS_PATH)


def test_copilot_hook_asks_before_the_submit_tool():
    """
    The Copilot hook names the tool as Copilot CLI does, and asks with the reason of the Claude hook.
    """
    claude_manifest = json.loads(CLAUDE_MANIFEST_PATH.read_text())
    claude_hooks = json.loads((REPOSITORY_PATH / claude_manifest["hooks"]).read_text())
    (claude_hook_entry,) = claude_hooks["hooks"]["PreToolUse"]
    claude_answer = read_hook_output(claude_hook_entry)["hookSpecificOutput"]

    (server_name,) = json.loads(SERVERS_PATH.read_text())["mcpServers"]
    copilot_manifest = json.loads(COPILOT_MANIFEST_PATH.read_text())
    copilot_hooks = json.loads((REPOSITORY_PATH / copilot_manifest["hooks"]).read_text())
    (hook,) = copilot_hooks["hooks"]["preToolUse"]

    # The name is built from the server and the tool, without the plugin; a hook that names another never runs.
    assert hook["matcher"] == f"{server_name}-{ASKED_TOOL_NAME}"
    assert read_hook_output({"hooks": [hook]}) == {
        "permissionDecision": "ask",
        "permissionDecisionReason": claude_answer["permissionDecisionReason"],
    }
