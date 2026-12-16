import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

DEVICE_CODE = "device-code_1"
USER_CODE = "ABCD-EFGH"


class FakePlatform(ThreadingHTTPServer):
    """
    The platform's sign-in and one of its API addresses. A test sets `answer` to what the user does on the sign-in page.
    """

    def __init__(self):
        super().__init__(("127.0.0.1", 0), FakePlatformRequestHandler)
        self.url = f"http://127.0.0.1:{self.server_port}"
        self.lock = threading.Lock()
        self.answer = "pending"
        self.pending_answers_before_approval = 0
        self.number_of_sign_ins = 0
        self.valid_tokens = set()


class FakePlatformRequestHandler(BaseHTTPRequestHandler):
    """
    Answers the requests of FakePlatform.
    """

    server: FakePlatform

    def log_message(self, *args) -> None:
        pass

    def send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in self.server.valid_tokens:
            self.send_json(401, {"status": "error", "data": {"message": "You must be logged in to do this."}})
        elif self.path == "/oidc/me":
            self.send_json(200, {"sub": "user"})
        else:
            self.send_json(200, {"status": "success", "data": [{"_id": "project-1", "name": "Fake project"}]})

    def do_POST(self) -> None:
        form = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        with self.server.lock:
            if self.path == "/oidc/device/auth":
                self.server.number_of_sign_ins += 1
                page_url = f"{self.server.url}/oidc/device"
                self.send_json(
                    200,
                    {
                        "device_code": DEVICE_CODE,
                        "user_code": USER_CODE,
                        "verification_uri": page_url,
                        "verification_uri_complete": f"{page_url}?user_code={USER_CODE}",
                        "expires_in": 600,
                    },
                )
            else:
                assert form["device_code"] == [DEVICE_CODE]
                assert form["grant_type"] == ["urn:ietf:params:oauth:grant-type:device_code"]
                self.send_token_response()

    def send_token_response(self) -> None:
        """
        Gives the token of an approved sign-in once, as the platform does.
        """
        if self.server.answer == "approved" and self.server.pending_answers_before_approval > 0:
            self.server.pending_answers_before_approval -= 1
            self.send_json(400, {"error": "authorization_pending"})
        elif self.server.answer == "approved":
            self.server.answer = "used"
            token = f"access-token_{self.server.number_of_sign_ins}"
            self.server.valid_tokens.add(token)
            self.send_json(
                200, {"access_token": token, "expires_in": 43200, "id_token": "a.b.c", "token_type": "Bearer"}
            )
        else:
            error = {"pending": "authorization_pending", "denied": "access_denied", "used": "invalid_grant"}
            self.send_json(400, {"error": error[self.server.answer], "error_description": "Fake"})
