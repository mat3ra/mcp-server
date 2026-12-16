import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .fake_platform import FakePlatform
from .utils import OTHER_HOST_ENTRY, TOKEN_FILENAME

SCRIPT_PATH = Path(__file__).parents[3] / "plugins" / "claude" / "scripts" / "sign_in.py"
PLATFORM_URL = "https://platform.mat3ra.com"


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
