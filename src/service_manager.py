"""Open WebUI lifecycle orchestration with loopback and process ledger safety."""

import os
import subprocess
import uuid
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional

from io_utils import atomic_write_json
from network_policy import offline_environment
from paths import ensure_within_root, safe_relative_path
from preflight import port_is_listening
from runtime import build_open_webui_command, wait_for_http


@dataclass(frozen=True)
class ServiceStartResult:
    pid: int
    url: str
    ledger_path: Path
    ownership_id: str


def _default_launcher(command, *, cwd, environment):
    return subprocess.Popen(
        command,
        cwd=str(cwd),
        env=dict(environment),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        shell=False,
        start_new_session=True,
    )


class OpenWebUIService:
    def __init__(
        self,
        root: Path,
        *,
        launcher: Callable = _default_launcher,
        port_checker: Callable[[int], bool] = port_is_listening,
        health_checker: Callable[[str], bool] = wait_for_http,
        process_identity: Optional[Callable[[int], Mapping[str, object]]] = None,
        browser_opener: Callable[[str], object] = webbrowser.open,
    ) -> None:
        self.root = Path(os.path.abspath(str(root)))
        self.launcher = launcher
        self.port_checker = port_checker
        self.health_checker = health_checker
        self.process_identity = process_identity or (lambda pid: {"start_time": 0.0})
        self.browser_opener = browser_opener

    def start(
        self,
        executable: Path,
        *,
        port: int = 8080,
        open_browser: bool = False,
    ) -> ServiceStartResult:
        executable_path = ensure_within_root(self.root, executable)
        venv_root = ensure_within_root(self.root, self.root / ".venv")
        ensure_within_root(venv_root, executable_path)
        if not executable_path.is_file() or executable_path.is_symlink():
            raise ValueError("Open WebUI実行ファイルを安全な通常ファイルとして確認できません。")
        if not os.access(str(executable_path), os.X_OK):
            raise ValueError("Open WebUI実行ファイルに実行権限がありません。")
        if self.port_checker(port):
            raise RuntimeError("ポート{}は既に使用中です。無関係プロセスは停止しません。".format(port))

        command = build_open_webui_command(executable_path, port)
        data_dir = self.root / "data" / "open-webui"
        data_dir.mkdir(parents=True, exist_ok=True)
        environment = offline_environment(os.environ)
        environment["DATA_DIR"] = str(data_dir)
        process = self.launcher(command, cwd=self.root, environment=environment)
        url = "http://127.0.0.1:{}".format(port)
        if not self.health_checker(url):
            try:
                process.terminate()
            except (AttributeError, OSError):
                pass
            raise RuntimeError("Open WebUIの準備完了を確認できませんでした。")

        identity = dict(self.process_identity(int(process.pid)))
        ownership_id = uuid.uuid4().hex
        ledger = self.root / "data" / "runtime_process.json"
        atomic_write_json(
            ledger,
            {
                "schema_version": 1,
                "pid": int(process.pid),
                "executable": str(executable_path),
                "start_time": float(identity.get("start_time", 0.0)),
                "port": int(port),
                "ownership_id": ownership_id,
                "command": command,
                "data_directory": safe_relative_path(self.root, data_dir),
            },
        )
        if open_browser:
            self.browser_opener(url)
        return ServiceStartResult(int(process.pid), url, ledger, ownership_id)
