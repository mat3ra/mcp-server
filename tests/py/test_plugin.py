import json
from pathlib import Path

REPOSITORY_PATH = Path(__file__).parents[2]
CLAUDE_MANIFEST_PATH = REPOSITORY_PATH / ".claude-plugin" / "plugin.json"
CODEX_MARKETPLACE_PATH = REPOSITORY_PATH / ".agents" / "plugins" / "marketplace.json"
SERVERS_PATH = REPOSITORY_PATH / ".mcp.json"
# The tool the plugin's hook asks about before Claude runs it.
ASKED_TOOL_NAME = "jobs_submit"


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


def test_codex_marketplace_uses_the_shared_server_icon_and_skill():
    marketplace = json.loads(CODEX_MARKETPLACE_PATH.read_text())
    entry = next(plugin for plugin in marketplace["plugins"] if plugin["name"] == "mat3ra")
    root = REPOSITORY_PATH / entry["source"]["path"]
    codex = json.loads((root / ".codex-plugin" / "plugin.json").read_text())
    claude = json.loads(CLAUDE_MANIFEST_PATH.read_text())

    assert codex["name"] == entry["name"] == claude["name"]
    assert (root / codex["mcpServers"]).samefile(SERVERS_PATH)
    for field in ("logo", "composerIcon"):
        assert (root / codex["interface"][field]).samefile(REPOSITORY_PATH / claude["icon"])
    skill = Path("skills/run-calculation/SKILL.md")
    assert (root / codex["skills"] / "run-calculation" / "SKILL.md").samefile(REPOSITORY_PATH / skill)
