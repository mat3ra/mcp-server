from mat3ra.api_client import APIClient
from mat3ra.api_client.tools.auth import login
from mcp.server.fastmcp import FastMCP

from ..annotations import SIGN_IN_ANNOTATIONS
from .source import CredentialSource


class EnvironmentCredentialSource(CredentialSource):
    """
    The login saved on this machine, shared by every call: for a server only its owner can reach.
    """

    sign_in_instruction = "log in with login"

    def get_api_client(self) -> APIClient:
        """
        Returns the API client of the login the login tool stored in the environment.
        """
        return APIClient.authenticate()

    def register_tools(self, app: FastMCP) -> None:
        """
        Registers the login tool on the server.
        """
        app.add_tool(login, title="Sign in to Mat3ra", annotations=SIGN_IN_ANNOTATIONS)
