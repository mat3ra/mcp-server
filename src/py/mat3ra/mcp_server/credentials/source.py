from abc import ABC, abstractmethod

from mat3ra.api_client import APIClient
from mcp.server.fastmcp import FastMCP


class CredentialSource(ABC):
    """
    Where the Mat3ra credentials of a tool call come from.
    """

    sign_in_instruction: str

    @abstractmethod
    def get_api_client(self) -> APIClient:
        """
        Returns the API client the current tool call acts with.
        """

    def register_tools(self, app: FastMCP) -> None:
        """
        Registers on the server the tools a caller signs in with; none unless the source has one.
        """
