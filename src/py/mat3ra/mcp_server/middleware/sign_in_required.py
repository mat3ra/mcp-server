from functools import partial
from http import HTTPStatus

from starlette.datastructures import URL, MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

SIGN_IN_DESCRIPTION = "Sign in to Mat3ra"


class SignInRequiredMiddleware:
    """
    Gives the response status 401 if the request has to sign in, keeping the body, which says why. On a 401 an MCP
    client signs the user in, or gets a new access token; an error inside a 200 response does not tell it to.
    """

    # Set in the state of a request that has to be answered with 401.
    STATE_KEY = "sign_in_required"

    def __init__(self, app: ASGIApp, metadata_path: str, scopes: list[str]):
        """
        Takes the app to wrap, the path the protected resource metadata is served under, and the scopes a client
        requests at sign-in.
        """
        self.app = app
        self.metadata_path = metadata_path
        self.scopes = scopes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Passes the request on, with a `send` that can change the status of an HTTP response. Anything that is not an
        HTTP request (the lifespan events of the app) is passed on as it is.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # The state every request object of this request shares: require_sign_in marks the request in it.
        scope.setdefault("state", {})
        await self.app(scope, receive, partial(self.send_response_message, scope, send))

    @classmethod
    def require_sign_in(cls, request: Request) -> None:
        """
        Marks the request for a 401 response.
        """
        setattr(request.state, cls.STATE_KEY, True)

    async def send_response_message(self, scope: Scope, send: Send, message: Message) -> None:
        """
        Sends the message of the response, its start with status 401 and the challenge if the request has to sign in.
        """
        if message["type"] == "http.response.start" and scope["state"].get(self.STATE_KEY):
            message["status"] = HTTPStatus.UNAUTHORIZED
            MutableHeaders(scope=message)["WWW-Authenticate"] = self.get_challenge(scope)
        await send(message)

    def get_challenge(self, scope: Scope) -> str:
        """
        Returns the WWW-Authenticate value: where the metadata of the address the request came to is, and the scopes
        to request.
        """
        url = URL(scope=scope)
        metadata_url = url.replace(path=f"{self.metadata_path}{url.path}", query="")
        # "invalid_token" also for a request with no token, where RFC 6750 would send no error: it is the challenge
        # Claude documents for a tool that needs sign-in.
        return (
            f'Bearer error="invalid_token", error_description="{SIGN_IN_DESCRIPTION}", '
            f'resource_metadata="{metadata_url}", scope="{" ".join(self.scopes)}"'
        )
