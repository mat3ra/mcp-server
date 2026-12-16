from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .utils import SIGN_IN_REJECTED_STATE

UNAUTHORIZED_STATUS = 401


class RejectedSignInMiddleware:
    """
    Gives the response status 401 if the request's sign-in was rejected, keeping the body, which says why. MCP clients
    get a new access token on a 401; an error inside a 200 response does not tell them to.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        state = scope.setdefault("state", {})

        async def send_with_status(message: Message) -> None:
            if message["type"] == "http.response.start" and state.get(SIGN_IN_REJECTED_STATE):
                message["status"] = UNAUTHORIZED_STATUS
                MutableHeaders(scope=message)["WWW-Authenticate"] = 'Bearer error="invalid_token"'
            await send(message)

        await self.app(scope, receive, send_with_status)
