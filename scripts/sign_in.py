"""
Signs a plugin that uses the hosted Mat3ra server in, with the platform's device login. Needs Python 3.9 or later and no
packages. Shared by the plugins of this repository; `deny` and `print_headers` print what Claude Code reads.

sign_in.py wait     Run by a hook before a tool that needs an account. Returns at once if signed in. Otherwise opens the
                    sign-in page in the browser and waits for the confirmation; if none comes, stops the tool call and
                    gives the agent the page's address and code for the user.
sign_in.py headers  Run by Claude Code when it connects to the server, and again when the server answers 401. Prints the
                    Authorization header with the saved access token.

The access token is sent only to platform.mat3ra.com and mcp.mat3ra.com. It is saved in the file that Mat3ra notebooks
and mat3ra-api-client also use, so one sign-in serves them all.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict

PLATFORM_URL = "https://platform.mat3ra.com"
OIDC_URL = f"{PLATFORM_URL}/oidc"
CLIENT_ID = "cli-device-client"
SCOPE = "openid profile email"
DEVICE_CODE_GRANT_TYPE = "urn:ietf:params:oauth:grant-type:device_code"

DIRECTORY = Path.home() / ".mat3ra"
# The tokens by OIDC address, in the format of mat3ra-api-client.
TOKEN_CACHE_PATH = DIRECTORY / "oidc_token_cache.json"
PENDING_SIGN_IN_PATH = DIRECTORY / "pending_sign_in.json"
LOCK_PATH = DIRECTORY / "sign_in.lock"

# Sent while signed out: the server rejects it with a 401, which makes Claude Code ask for the headers again.
SIGNED_OUT_TOKEN = "signed-out"
# An access token this close to expiring is not used.
TOKEN_EXPIRY_MARGIN_SECONDS = 300
PENDING_EXPIRY_MARGIN_SECONDS = 10
DEFAULT_TOKEN_LIFETIME_SECONDS = 3600
WAIT_SECONDS = 120
POLLING_INTERVAL_SECONDS = 3
REQUEST_TIMEOUT_SECONDS = 10
# Claude Code stops the headers command after 10 seconds.
TOKEN_CHECK_TIMEOUT_SECONDS = 5
# Longer than a request can take: the call that held the lock was stopped.
LOCK_TIMEOUT_SECONDS = 15
STILL_PENDING_ERRORS = ("authorization_pending", "slow_down")
UNAUTHORIZED_STATUS = 401


def read_json(path: Path) -> Dict[str, Any]:
    """
    Returns the file's data, or nothing if there is no such file or it cannot be read as JSON.
    """
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, data: Dict[str, Any]) -> None:
    """
    Writes the file in one step, readable by the user alone, so that a call running beside this one never reads half.
    """
    descriptor, temporary_path = tempfile.mkstemp(dir=path.parent, prefix=path.name)
    with os.fdopen(descriptor, "w") as file:
        json.dump(data, file)
    os.replace(temporary_path, path)


def delete_file(path: Path) -> None:
    """
    Deletes the file if it exists.
    """
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def is_unexpired(entry: Dict[str, Any], margin_seconds: int) -> bool:
    return entry.get("expires_at", 0) > time.time() + margin_seconds


def read_token() -> str:
    """
    Returns the saved access token, or an empty string if there is none or it expires soon.
    """
    entry = read_json(TOKEN_CACHE_PATH).get(OIDC_URL) or {}
    return entry.get("access_token", "") if is_unexpired(entry, TOKEN_EXPIRY_MARGIN_SECONDS) else ""


def save_token(token_data: Dict[str, Any]) -> None:
    expires_at = time.time() + token_data.get("expires_in", DEFAULT_TOKEN_LIFETIME_SECONDS)
    write_json(TOKEN_CACHE_PATH, {**read_json(TOKEN_CACHE_PATH), OIDC_URL: {**token_data, "expires_at": expires_at}})


def forget_token() -> None:
    """
    Removes the saved access token, keeping those of other Mat3ra hosts.
    """
    write_json(TOKEN_CACHE_PATH, {url: entry for url, entry in read_json(TOKEN_CACHE_PATH).items() if url != OIDC_URL})


def post_form(url: str, form_data: Dict[str, str]) -> Dict[str, Any]:
    """
    Returns the JSON answer to the form, also when its status is an error: a pending sign-in is answered with one.
    """
    body = urllib.parse.urlencode(form_data).encode()
    try:
        with urllib.request.urlopen(url, data=body, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        with error:
            return json.load(error)


def is_token_rejected(token: str) -> bool:
    """
    Returns whether the platform answers that the token is not valid; not if the platform cannot be reached.
    """
    request = urllib.request.Request(f"{OIDC_URL}/me", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=TOKEN_CHECK_TIMEOUT_SECONDS):
            return False
    except urllib.error.HTTPError as error:
        with error:
            return error.code == UNAUTHORIZED_STATUS
    except OSError:
        return False


def open_browser(url: str) -> None:
    """
    Opens the page in a process of its own: a browser may run until it is closed, and may print to the hook's output.
    """
    subprocess.Popen(
        [sys.executable, "-m", "webbrowser", url],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def read_pending_sign_in() -> Dict[str, Any]:
    """
    Returns the sign-in that waits for the user, or nothing if there is none or it expires soon.
    """
    pending_sign_in = read_json(PENDING_SIGN_IN_PATH)
    return pending_sign_in if is_unexpired(pending_sign_in, PENDING_EXPIRY_MARGIN_SECONDS) else {}


def request_sign_in() -> Dict[str, Any]:
    """
    Starts a sign-in on the platform, saves it as the pending one and opens its page.
    """
    sign_in = post_form(f"{OIDC_URL}/device/auth", {"client_id": CLIENT_ID, "scope": SCOPE})
    pending_sign_in = {
        "device_code": sign_in["device_code"],
        "user_code": sign_in["user_code"],
        "page_url": sign_in["verification_uri_complete"],
        "expires_at": time.time() + sign_in["expires_in"],
    }
    if not pending_sign_in["page_url"].startswith(f"{PLATFORM_URL}/"):
        raise ValueError("the sign-in page is not on the platform")
    write_json(PENDING_SIGN_IN_PATH, pending_sign_in)
    open_browser(pending_sign_in["page_url"])
    return pending_sign_in


def get_or_start_sign_in() -> Dict[str, Any]:
    """
    Returns the pending sign-in, starting one if there is none. An agent can call several tools at once: the lock makes
    them share one page.
    """
    deadline = time.time() + LOCK_TIMEOUT_SECONDS
    while True:
        pending_sign_in = read_pending_sign_in()
        if pending_sign_in:
            return pending_sign_in
        try:
            os.close(os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            if time.time() > deadline:
                delete_file(LOCK_PATH)
            time.sleep(0.2)
            continue
        try:
            return read_pending_sign_in() or request_sign_in()
        finally:
            delete_file(LOCK_PATH)


def deny(reason: str) -> None:
    """
    Stops the tool call that the hook runs before, and gives the agent the reason.
    """
    decision = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}
    print(json.dumps({"hookSpecificOutput": decision}))


def wait_for_sign_in() -> None:
    """
    Returns once there is an access token, or stops the tool call if the user does not confirm the sign-in.
    """
    if read_token():
        return

    DIRECTORY.mkdir(exist_ok=True)
    try:
        sign_in = get_or_start_sign_in()
    except (OSError, ValueError, KeyError) as error:
        deny(f"Could not start signing in to Mat3ra at {PLATFORM_URL}: {error}. Tell the user.")
        return

    form_data = {
        "client_id": CLIENT_ID,
        "grant_type": DEVICE_CODE_GRANT_TYPE,
        "device_code": sign_in["device_code"],
    }
    deadline = time.time() + WAIT_SECONDS
    while time.time() < deadline:
        try:
            token_data = post_form(f"{OIDC_URL}/token", form_data)
        except (OSError, ValueError):
            token_data = {}
        if token_data.get("access_token"):
            save_token(token_data)
            delete_file(PENDING_SIGN_IN_PATH)
            return
        is_refused = "error" in token_data and token_data["error"] not in STILL_PENDING_ERRORS
        time.sleep(1 if is_refused else POLLING_INTERVAL_SECONDS)
        # The token is given out once: a call waiting beside this one may have received it.
        if read_token():
            return
        if is_refused:
            delete_file(PENDING_SIGN_IN_PATH)
            deny(
                "The Mat3ra sign-in was cancelled or expired. Ask the user whether to try again; calling the tool again "
                "opens a new sign-in page."
            )
            return
    deny(
        f"Not signed in to Mat3ra yet. Ask the user to open {sign_in['page_url']} and confirm the code "
        f"{sign_in['user_code']}, then call the tool again."
    )


def print_headers() -> None:
    """
    Prints the headers for the server. A token revoked before its time is forgotten, so the next tool call signs in again.
    """
    token = read_token()
    if token and is_token_rejected(token):
        forget_token()
        token = ""
    print(json.dumps({"Authorization": f"Bearer {token or SIGNED_OUT_TOKEN}"}))


FUNCTION_BY_MODE = {"wait": wait_for_sign_in, "headers": print_headers}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in FUNCTION_BY_MODE:
        sys.exit("Usage: sign_in.py wait|headers")
    FUNCTION_BY_MODE[sys.argv[1]]()
