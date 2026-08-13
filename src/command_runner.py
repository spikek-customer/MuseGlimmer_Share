"""Non-shell child-process execution with bounded, redacted results."""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence, Union

from errors import ExternalCommandError, ValidationError
from logging_config import redact_text


@dataclass(frozen=True)
class CommandResult:
    command: tuple
    returncode: int
    stdout: str
    stderr: str


class CommandRunner:
    """Execute an explicit argument list without invoking a command shell."""

    def run(
        self,
        command: Union[str, Sequence[str]],
        *,
        cwd: Optional[Path] = None,
        environment: Optional[Mapping[str, str]] = None,
        timeout: float = 600.0,
        check: bool = True,
        shell: bool = False,
    ) -> CommandResult:
        if isinstance(command, (str, bytes)) or not command:
            raise ValidationError("コマンドは文字列ではなく引数の一覧で指定してください。")
        if shell:
            raise ValidationError("シェル経由のコマンド実行は禁止されています。")
        arguments = [str(item) for item in command]
        if any("\x00" in item for item in arguments):
            raise ValidationError("コマンド引数にNUL文字は使用できません。")
        completed = subprocess.run(
            arguments,
            cwd=str(cwd) if cwd else None,
            env=dict(environment) if environment is not None else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
            check=False,
        )
        result = CommandResult(
            command=tuple(arguments),
            returncode=completed.returncode,
            stdout=redact_text(completed.stdout[-65536:]),
            stderr=redact_text(completed.stderr[-65536:]),
        )
        if check and result.returncode != 0:
            raise ExternalCommandError(
                "外部コマンドが終了コード{}で失敗しました。{}".format(
                    result.returncode, result.stderr.strip()
                )
            )
        return result
