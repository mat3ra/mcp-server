from abc import ABC, abstractmethod

from mat3ra.api_client import APIClient
from mcp.server.fastmcp import FastMCP


class CredentialSource(ABC):
    """
    Where the Mat3ra credentials of a tool call come from.
    """

    sign_in_instruction: str
    # The servers that sign users in for this one with OAuth; none if the source does not take access tokens.
    authorization_servers: list[str] = []

    @abstractmethod
    def get_api_client(self) -> APIClient:
        """
        Returns the API client the current tool call acts with.
        """

    def handle_rejected_credentials(self) -> None:
        """
        Called when the platform rejects the credentials of the current tool call; does nothing unless the source can act
        on it.
        """

    def register_tools(self, app: FastMCP) -> None:
        """
        Registers on the server the tools a caller signs in with; none unless the source has one.
        """
