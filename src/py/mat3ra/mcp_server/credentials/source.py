from abc import ABC, abstractmethod

from mat3ra.api_client import APIClient
from mcp.server.fastmcp import FastMCP


class CredentialSource(ABC):
    """
    Where the Mat3ra credentials of a tool call come from.
    """

    # What the server tells a client: how to sign in, and how to run example code. The second is a command for the
    # machine the server runs on, so a source whose server runs elsewhere has none.
    sign_in_instruction: str
    run_examples_instruction: str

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

    def register_routes(self, app: FastMCP) -> None:
        """
        Registers on the server the addresses a client reads to sign in; none unless the source has one.
        """

    def register_tools(self, app: FastMCP) -> None:
        """
        Registers on the server the tools a caller signs in with; none unless the source has one.
        """
