import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

PLUGINS_DIRECTORY = Path(__file__).resolve().parents[2] / "plugins"
DISCOVERY = {
    "issuer": "https://platform.mat3ra.com",
    "authorization_endpoint": "https://platform.mat3ra.com/oidc/auth",
    "token_endpoint": "https://platform.mat3ra.com/oidc/token",
}


def build_package(directory, discovery):
    metadata = directory / "discovery.json"
    metadata.write_text(json.dumps(discovery))
    output = directory / "hosted.zip"
    subprocess.run(
        [
            sys.executable,
            str(PLUGINS_DIRECTORY / "package_hosted_openai.py"),
            "--client-id",
            "test-client",
            "--discovery",
            str(metadata),
            "--output",
            str(output),
        ],
        check=True,
    )
    return output


def test_hosted_plugin_uses_the_desktop_listing_and_skill(tmp_path):
    with ZipFile(build_package(tmp_path, DISCOVERY)) as archive:
        shared_files = {"plugin.json", "assets/mat3ra.svg", "skills/run-calculation/SKILL.md"}
        assert set(archive.namelist()) == shared_files | {"mcp.json"}
        for filename in shared_files:
            assert archive.read(filename) == (PLUGINS_DIRECTORY / "openai" / filename).read_bytes()
        server = json.loads(archive.read("mcp.json"))["mcpServers"]["mat3ra"]

    assert server["type"] == "streamable-http"
    assert server["url"] == "https://mcp.mat3ra.com/mcp"
    assert "command" not in server
    assert server["extensions"]["com.openai"]["auth"] == {
        "type": "mixed",
        "authorizationUrl": DISCOVERY["authorization_endpoint"],
        "tokenUrl": DISCOVERY["token_endpoint"],
        "client": {"mode": "provided", "clientId": "test-client"},
    }


@pytest.mark.parametrize("field", DISCOVERY)
def test_hosted_plugin_rejects_untrusted_discovery(tmp_path, field):
    with pytest.raises(subprocess.CalledProcessError):
        build_package(tmp_path, {**DISCOVERY, field: "https://other.example.com/oidc"})
    assert not (tmp_path / "hosted.zip").exists()
