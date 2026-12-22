"""Package the Mat3ra plugin for the OpenAI directory using a registered OAuth client."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

PLUGIN_DIRECTORY = Path(__file__).parent / "openai"
PLATFORM_URL = "https://platform.mat3ra.com"


def platform_endpoint(address: str) -> str:
    endpoint = urlsplit(address)
    if f"{endpoint.scheme}://{endpoint.netloc}" != PLATFORM_URL or not endpoint.path:
        raise ValueError(f"Expected an HTTPS endpoint on {PLATFORM_URL}")
    return address


def package_plugin(client_id: str, discovery: dict, output: Path) -> None:
    if not client_id.strip() or discovery["issuer"].rstrip("/") != PLATFORM_URL:
        raise ValueError("Provide a registered client ID and the Mat3ra discovery document")

    authentication = {
        "type": "mixed",
        "authorizationUrl": platform_endpoint(discovery["authorization_endpoint"]),
        "tokenUrl": platform_endpoint(discovery["token_endpoint"]),
        "client": {"mode": "provided", "clientId": client_id},
    }
    server = {
        "type": "streamable-http",
        "url": "https://mcp.mat3ra.com/mcp",
        "extensions": {"com.openai": {"auth": authentication}},
    }
    configuration = {"mcpServers": {"mat3ra": server}}
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for filename in ("plugin.json", "assets/mat3ra.svg", "skills/run-calculation/SKILL.md"):
            archive.write(PLUGIN_DIRECTORY / filename, filename)
        archive.writestr("mcp.json", json.dumps(configuration, indent=4) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--discovery", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    package_plugin(arguments.client_id, json.loads(arguments.discovery.read_text()), arguments.output)
