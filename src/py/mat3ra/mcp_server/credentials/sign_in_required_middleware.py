from starlette.datastructures import URL, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .utils import PROTECTED_RESOURCE_METADATA_PATH, SIGN_IN_REQUIRED_STATE, SIGN_IN_SCOPES

UNAUTHORIZED_STATUS = 401


class SignInRequiredMiddleware:
    """
    Gives the response status 401 if the request has to sign in, keeping the body, which says why. On a 401 an MCP
    client signs the user in, or gets a new access token; an error inside a 200 response does not tell it to.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        state = scope.setdefault("state", {})

        async def send_with_status(message: Message) -> None:
            if message["type"] == "http.response.start" and state.get(SIGN_IN_REQUIRED_STATE):
                message["status"] = UNAUTHORIZED_STATUS
                MutableHeaders(scope=message)["WWW-Authenticate"] = self.get_challenge(scope)
            await send(message)

        await self.app(scope, receive, send_with_status)

    @staticmethod
    def get_challenge(scope: Scope) -> str:
        """
        Returns the WWW-Authenticate value: where the metadata of the address the request came to is, and the scopes
        to request.
        """
        url = URL(scope=scope)
        metadata_url = url.replace(path=f"{PROTECTED_RESOURCE_METADATA_PATH}{url.path}", query="")
        return (
            'Bearer error="invalid_token", error_description="Sign in to Mat3ra", '
            f'resource_metadata="{metadata_url}", scope="{" ".join(SIGN_IN_SCOPES)}"'
        )
