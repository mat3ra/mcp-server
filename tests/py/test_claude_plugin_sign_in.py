import json
import os
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from fake_platform import USER_CODE, FakePlatform
from mat3ra.api_client.tools.auth.settings import OIDC_TOKEN_CACHE_FILENAME
from mat3ra.api_client.tools.auth.token import get_token_from_cache

SCRIPT_PATH = Path(__file__).parents[2] / "plugins" / "claude" / "scripts" / "sign_in.py"
PLATFORM_URL = "https://platform.mat3ra.com"
TOKEN_FILENAME = "oidc_token_cache.json"
OTHER_HOST_ENTRY = {"https://other.mat3ra.com/oidc": {"access_token": "other-token", "expires_at": 1}}
TOKEN_CACHE_PATH_OF_API_CLIENT = Path(OIDC_TOKEN_CACHE_FILENAME)
SIGNED_OUT_HEADERS = {"Authorization": "Bearer signed-out"}


@pytest.fixture
def platform():
    """
    A running fake platform.
    """
    platform = FakePlatform()
    threading.Thread(target=platform.serve_forever, daemon=True).start()
    yield platform
    platform.shutdown()
    platform.server_close()


class SignInScript:
    """
    The plugin's sign-in script, pointed at the fake platform, with its own home directory and a fake browser.
    """

    def __init__(self, directory: Path, platform: FakePlatform, wait_seconds: int = 6):
        self.home = directory / "home with space"
        self.opened_pages_path = directory / "opened_pages"
        self.path = directory / "sign_in.py"
        self.oidc_url = f"{platform.url}/oidc"
        self.token_path = self.home / ".mat3ra" / TOKEN_FILENAME
        browser = directory / "browser"
        self.home.mkdir()
        text = SCRIPT_PATH.read_text()
        for old, new in [
            (f'PLATFORM_URL = "{PLATFORM_URL}"', f'PLATFORM_URL = "{platform.url}"'),
            ("\nWAIT_SECONDS = 120\n", f"\nWAIT_SECONDS = {wait_seconds}\n"),
            ("\nPOLLING_INTERVAL_SECONDS = 3\n", "\nPOLLING_INTERVAL_SECONDS = 1\n"),
        ]:
            assert text.count(old) == 1
            text = text.replace(old, new)
        self.path.write_text(text)
        browser.write_text(f'#!/bin/sh\necho "$1" >>"{self.opened_pages_path}"\n')
        browser.chmod(0o755)
        self.environment = {**os.environ, "HOME": str(self.home), "BROWSER": f"{browser} %s"}

    def start(self, mode: str) -> subprocess.Popen:
        return subprocess.Popen(
            [sys.executable, str(self.path), mode],
            env=self.environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def get_output(self, process: subprocess.Popen) -> dict:
        """
        Returns the JSON the script prints, empty if it prints nothing.
        """
        output, errors = process.communicate(timeout=60)
        assert process.returncode == 0 and errors == ""
        return json.loads(output) if output else {}

    def run(self, mode: str) -> dict:
        return self.get_output(self.start(mode))

    def save_token(self, token: str, expires_in: int) -> None:
        self.token_path.parent.mkdir(exist_ok=True)
        entry = {"access_token": token, "expires_at": time.time() + expires_in}
        self.token_path.write_text(json.dumps({**OTHER_HOST_ENTRY, self.oidc_url: entry}))

    def read_token_cache(self) -> dict:
        return json.loads(self.token_path.read_text())

    def get_opened_pages(self) -> list[str]:
        time.sleep(1)  # the page is opened in the background
        return self.opened_pages_path.read_text().splitlines() if self.opened_pages_path.exists() else []


@pytest.fixture
def script(tmp_path, platform):
    return SignInScript(tmp_path, platform)


def get_denial(output: dict) -> str:
    """
    Returns the reason the hook stops the tool call with.
    """
    decision = output["hookSpecificOutput"]
    assert decision["hookEventName"] == "PreToolUse" and decision["permissionDecision"] == "deny"
    return decision["permissionDecisionReason"]


def test_sign_in(script, platform):
    assert script.run("headers") == SIGNED_OUT_HEADERS
    platform.answer, platform.pending_answers_before_approval = "approved", 2

    assert script.run("wait") == {}

    assert script.run("headers") == {"Authorization": "Bearer access-token_1"}
    assert script.get_opened_pages() == [f"{platform.url}/oidc/device?user_code={USER_CODE}"]
    assert stat.S_IMODE(script.token_path.stat().st_mode) == 0o600
    assert [path.name for path in script.token_path.parent.iterdir()] == [TOKEN_FILENAME]

    assert script.run("wait") == {}
    assert platform.number_of_sign_ins == 1


def test_unconfirmed_sign_in_is_resumed(script, platform):
    reason = get_denial(script.run("wait"))
    assert USER_CODE in reason and f"{platform.url}/oidc/device" in reason
    platform.answer = "approved"

    assert script.run("wait") == {}

    assert platform.number_of_sign_ins == 1 and len(script.get_opened_pages()) == 1


def test_denied_sign_in(script, platform):
    platform.answer = "denied"
    assert "cancelled" in get_denial(script.run("wait"))

    platform.answer = "approved"
    assert script.run("wait") == {}
    assert platform.number_of_sign_ins == 2


def test_parallel_calls_share_one_sign_in(script, platform):
    platform.answer, platform.pending_answers_before_approval = "approved", 5

    processes = [script.start("wait") for _ in range(4)]

    assert [script.get_output(process) for process in processes] == [{}] * 4
    assert platform.number_of_sign_ins == 1 and len(script.get_opened_pages()) == 1


@pytest.mark.parametrize("expires_in", [-10, 60])
def test_expired_token(script, platform, expires_in):
    platform.valid_tokens.add("old-token")
    script.save_token("old-token", expires_in)
    platform.answer = "approved"

    assert script.run("headers") == SIGNED_OUT_HEADERS
    assert script.run("wait") == {}
    assert script.run("headers") == {"Authorization": "Bearer access-token_1"}
    assert OTHER_HOST_ENTRY.items() <= script.read_token_cache().items()


def test_token_cache_is_shared_with_api_client(script, platform):
    platform.answer = "approved"
    script.run("wait")

    entry = get_token_from_cache(script.read_token_cache(), script.oidc_url)

    assert entry["access_token"] == "access-token_1"
    assert TOKEN_CACHE_PATH_OF_API_CLIENT.name == TOKEN_FILENAME


def test_revoked_token(script, platform):
    script.save_token("revoked-token", 3600)

    assert script.run("headers") == SIGNED_OUT_HEADERS
    assert script.read_token_cache() == OTHER_HOST_ENTRY


def test_platform_unreachable(script, platform):
    script.save_token("saved-token", 3600)
    platform.shutdown()
    platform.server_close()

    assert script.run("headers") == {"Authorization": "Bearer saved-token"}
    script.token_path.unlink()
    assert "Could not start signing in" in get_denial(script.run("wait"))
