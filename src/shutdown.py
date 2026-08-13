"""Process identity checks and ownership-gated graceful shutdown."""

import os
import signal
import time
from dataclasses import dataclass
from typing import Callable, Mapping, Optional

from errors import ProcessOwnershipError


IDENTITY_FIELDS = ("pid", "executable", "start_time", "port", "ownership_id")


def is_owned_process(
    record: Mapping[str, object],
    current: Mapping[str, object],
) -> bool:
    """Return true only when all stable process identity fields match exactly."""

    if any(field not in record or field not in current for field in IDENTITY_FIELDS):
        return False
    try:
        return (
            int(record["pid"]) == int(current["pid"])
            and os.path.abspath(str(record["executable"]))
            == os.path.abspath(str(current["executable"]))
            and float(record["start_time"]) == float(current["start_time"])
            and int(record["port"]) == int(current["port"])
            and str(record["ownership_id"]) == str(current["ownership_id"])
        )
    except (TypeError, ValueError, OSError):
        return False


@dataclass(frozen=True)
class ShutdownResult:
    pid: int
    graceful: bool
    forced: bool


def stop_owned_process(
    record: Mapping[str, object],
    inspect_process: Callable[[int], Optional[Mapping[str, object]]],
    *,
    timeout_seconds: float = 5.0,
    send_signal: Callable[[int, int], None] = os.kill,
    monotonic: Callable[[], float] = time.monotonic,
    sleeper: Callable[[float], None] = time.sleep,
) -> ShutdownResult:
    """Stop only a process whose complete live identity matches the ledger.

    The function never scans by name and never treats a listening port or PID as
    sufficient proof. Force termination is attempted only after rechecking the
    same identity following a graceful timeout.
    """

    try:
        pid = int(record["pid"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ProcessOwnershipError("プロセス記録に有効なPIDがありません。") from exc
    current = inspect_process(pid)
    if current is None:
        return ShutdownResult(pid=pid, graceful=True, forced=False)
    if not is_owned_process(record, current):
        raise ProcessOwnershipError("対象プロセスの所有権を確認できないため停止しません。")

    send_signal(pid, signal.SIGTERM)
    deadline = monotonic() + max(0.0, timeout_seconds)
    while monotonic() < deadline:
        sleeper(0.1)
        if inspect_process(pid) is None:
            return ShutdownResult(pid=pid, graceful=True, forced=False)

    current = inspect_process(pid)
    if current is None:
        return ShutdownResult(pid=pid, graceful=True, forced=False)
    if not is_owned_process(record, current):
        raise ProcessOwnershipError("待機中にPIDが再利用されたため強制停止しません。")
    send_signal(pid, signal.SIGKILL)
    return ShutdownResult(pid=pid, graceful=False, forced=True)
