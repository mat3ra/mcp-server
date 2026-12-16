import threading
from http.server import ThreadingHTTPServer

from .mock_platform_request_handler import MockPlatformRequestHandler


class MockPlatform(ThreadingHTTPServer):
    """
    The platform's sign-in and one of its API addresses. A test sets `answer` to what the user does on the sign-in page.
    """

    def __init__(self):
        super().__init__(("127.0.0.1", 0), MockPlatformRequestHandler)
        self.url = f"http://127.0.0.1:{self.server_port}"
        self.lock = threading.Lock()
        self.answer = "pending"
        self.pending_answers_before_approval = 0
        self.number_of_sign_ins = 0
        self.valid_tokens = set()
