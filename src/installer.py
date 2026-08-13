"""Approval-gated, restartable virtual-environment installation planning."""

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from command_runner import CommandRunner
from errors import ApprovalError, ExternalCommandError, IntegrityError
from io_utils import atomic_write_json
from manifest import OwnershipManifest, ResourceKind
from paths import ensure_within_root


@dataclass(frozen=True)
class InstallStep:
    step_id: str
    summary: str
    command: Tuple[str, ...]
    network_required: bool


@dataclass(frozen=True)
class InstallPlan:
    plan_id: str
    root: Path
    steps: Tuple[InstallStep, ...]
    approval_token: str


class Installer:
    def __init__(
        self,
        root: Path,
        *,
        runner: Optional[CommandRunner] = None,
        manifest_path: Optional[Path] = None,
    ) -> None:
        self.root = Path(os.path.abspath(str(root)))
        self.runner = runner or CommandRunner()
        self.manifest_path = manifest_path or self.root / "data" / "ownership.json"

    def plan(self, python_executable: str) -> InstallPlan:
        """Create a deterministic read-only plan and its exact approval phrase."""

        if not os.path.isabs(python_executable):
            raise ValueError("Python実行ファイルは診断済みの絶対パスで指定してください。")
        venv = self.root / ".venv"
        venv_python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        lock = self.root / "requirements.lock"
        commands = (
            InstallStep(
                "create-venv",
                "プロジェクト専用のPython仮想環境を作成",
                (python_executable, "-m", "venv", str(venv)),
                False,
            ),
            InstallStep(
                "install-locked-dependencies",
                "ハッシュ固定された依存関係を仮想環境へ導入",
                (str(venv_python), "-m", "pip", "install", "--require-hashes", "-r", str(lock)),
                True,
            ),
        )
        digest_input = json.dumps(
            [list(step.command) for step in commands], ensure_ascii=True, separators=(",", ":")
        ).encode("utf-8")
        plan_id = hashlib.sha256(digest_input).hexdigest()[:16]
        return InstallPlan(plan_id, self.root, commands, "INSTALL " + plan_id)

    def execute(self, plan: InstallPlan, approval_token: str) -> Path:
        if approval_token != plan.approval_token:
            raise ApprovalError("インストール計画の承認文字列が一致しません。")
        if Path(os.path.abspath(str(plan.root))) != self.root:
            raise IntegrityError("別のプロジェクト用インストール計画は実行できません。")
        completed = []
        for step in plan.steps:
            result = self.runner.run(step.command, cwd=self.root)
            if result.returncode != 0:
                raise ExternalCommandError("{} に失敗しました。".format(step.summary))
            completed.append(step.step_id)

        manifest = OwnershipManifest(self.root, self.manifest_path)
        venv = self.root / ".venv"
        if venv.exists():
            manifest.register(venv, ResourceKind.DIRECTORY)
            manifest.save()
        state_path = ensure_within_root(
            self.root, self.root / "data" / "install_state.json", allow_missing=True
        )
        return atomic_write_json(
            state_path,
            {"schema_version": 1, "plan_id": plan.plan_id, "completed_steps": completed},
        )
