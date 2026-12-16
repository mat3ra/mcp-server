import stat
import threading
from pathlib import Path

import pytest
from claude_plugin.fake_platform import FakePlatform
from claude_plugin.sign_in_script import SignInScript
from claude_plugin.utils import OTHER_HOST_ENTRY, TOKEN_FILENAME, USER_CODE
from mat3ra.api_client.tools.auth.settings import OIDC_TOKEN_CACHE_FILENAME
from mat3ra.api_client.tools.auth.token import get_token_from_cache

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
