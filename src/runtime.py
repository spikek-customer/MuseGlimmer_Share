"""Safe Open WebUI command construction and process ownership checks."""

import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from errors import ValidationError


def build_open_webui_command(executable: Path, port: int = 8080) -> List[str]:
    if not 1024 <= int(port) <= 65535:
        raise ValidationError("ポート番号は1024〜65535で指定してください。")
    return [str(executable), "serve", "--host", "127.0.0.1", "--port", str(port)]


def process_matches_record(
    record: Mapping[str, object],
    current_pid: int,
    current_command: str,
    current_started_at: float,
) -> bool:
    """Require PID, executable marker, and start time to match."""

    try:
        expected_pid = int(record["pid"])
        executable = os.path.abspath(str(record["executable"]))
        expected_started = float(record["started_at"])
    except (KeyError, TypeError, ValueError):
        return False
    if expected_pid != int(current_pid) or expected_started != float(current_started_at):
        return False
    command_executable = current_command.strip().split(" ", 1)[0]
    return os.path.abspath(command_executable) == executable


def wait_for_http(
    url: str,
    *,
    timeout_seconds: float = 30.0,
    interval_seconds: float = 0.5,
    opener=urllib.request.urlopen,
) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with opener(url, timeout=min(2.0, interval_seconds + 1.0)) as response:
                if 200 <= int(response.status) < 500:
                    return True
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(interval_seconds)
    return False
