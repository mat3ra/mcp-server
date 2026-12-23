import json
import os
from functools import partial

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse

DOMAIN_VERIFICATION_TOKENS_ENV_VAR = "MAT3RA_MCP_DOMAIN_VERIFICATION_TOKENS"
WELL_KNOWN_PATH = "/.well-known"


class DomainVerification:
    """
    The tokens that prove to other services who runs this server. A service such as a plugin directory issues a token
    for the server's address, then reads it back from a file under /.well-known. Which services, and their tokens, is
    configuration of a deployment, so the server names none of them.
    """

    def __init__(self, tokens_by_file_name: dict[str, str]) -> None:
        self.tokens_by_file_name = tokens_by_file_name

    @classmethod
    def from_environment(cls) -> "DomainVerification":
        """
        Returns the verification of the JSON object in MAT3RA_MCP_DOMAIN_VERIFICATION_TOKENS, which maps a file name
        under /.well-known to its token. Unset, as for a local server, there is nothing to verify.
        """
        return cls(json.loads(os.environ.get(DOMAIN_VERIFICATION_TOKENS_ENV_VAR, "{}")))

    def register_routes(self, app: FastMCP) -> None:
        """
        Registers one route for each token, at the file name its service reads. Other addresses under /.well-known
        are left alone, so a file with no token is not found.
        """
        for file_name, token in self.tokens_by_file_name.items():
            path = f"{WELL_KNOWN_PATH}/{file_name}"
            app.custom_route(path, methods=["GET"])(partial(self.give_token, token))

    async def give_token(self, token: str, request: Request) -> PlainTextResponse:
        """
        Returns the token as plain text, with nothing around it: the service compares the whole answer.
        """
        return PlainTextResponse(token)
