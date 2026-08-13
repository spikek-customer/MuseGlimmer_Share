"""Read-only compatibility and capacity diagnostics."""

import os
import platform
import shutil
import socket
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple


GIB = 1024 ** 3


class Compatibility(str, Enum):
    RECOMMENDED = "recommended"
    LIMITED = "limited"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class HardwareAssessment:
    compatibility: Compatibility
    message: str
    memory_bytes: int
    free_bytes: int


@dataclass(frozen=True)
class StorageEstimate:
    components: Dict[str, int]

    @property
    def total(self) -> int:
        return sum(self.components.values())


@dataclass(frozen=True)
class PortState:
    port: int
    listening: bool


@dataclass(frozen=True)
class PreflightReport:
    os_name: str
    os_release: str
    architecture: str
    python_version: Tuple[int, int, int]
    python_supported: bool
    memory_bytes: int
    free_bytes: int
    commands: Dict[str, Optional[str]]
    ports: Tuple[PortState, ...]
    hardware: HardwareAssessment
    storage: StorageEstimate

    def to_dict(self) -> Dict[str, object]:
        result = asdict(self)
        result["hardware"]["compatibility"] = self.hardware.compatibility.value
        result["storage"]["total"] = self.storage.total
        return result


def is_supported_python(version: Sequence[int]) -> bool:
    return tuple(version[:2]) in ((3, 11), (3, 12))


def estimate_required_bytes() -> StorageEstimate:
    return StorageEstimate(
        {
            "model": 20 * GIB,
            "python": 6 * GIB,
            "rag": 2 * GIB,
            "working_space": 8 * GIB,
        }
    )


def evaluate_hardware(memory_bytes: int, free_bytes: int) -> HardwareAssessment:
    required = estimate_required_bytes().total
    if free_bytes < required:
        return HardwareAssessment(
            Compatibility.UNSUPPORTED,
            "空き容量が不足しています。36GiB以上を確保してください。",
            memory_bytes,
            free_bytes,
        )
    if memory_bytes <= 0:
        return HardwareAssessment(
            Compatibility.LIMITED,
            "物理メモリを検出できませんでした。容量を手動確認してください。",
            memory_bytes,
            free_bytes,
        )
    if memory_bytes < 24 * GIB:
        return HardwareAssessment(
            Compatibility.LIMITED,
            "24GiB未満では30Bモデルを推奨しません。軽量モデルを検討してください。",
            memory_bytes,
            free_bytes,
        )
    return HardwareAssessment(
        Compatibility.RECOMMENDED,
        "初期推奨条件を満たしています。実際の速度は受入試験で確認してください。",
        memory_bytes,
        free_bytes,
    )


def _physical_memory() -> int:
    if sys.platform == "darwin":
        try:
            import ctypes

            value = ctypes.c_uint64()
            size = ctypes.c_size_t(ctypes.sizeof(value))
            status = ctypes.CDLL(None).sysctlbyname(
                b"hw.memsize", ctypes.byref(value), ctypes.byref(size), None, 0
            )
            return int(value.value) if status == 0 else 0
        except (AttributeError, OSError, ValueError):
            return 0
    if sys.platform.startswith("linux"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return int(pages * page_size)
        except (OSError, ValueError):
            return 0
    if os.name == "nt":
        try:
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("memory_load", ctypes.c_ulong),
                    ("total_phys", ctypes.c_ulonglong),
                    ("avail_phys", ctypes.c_ulonglong),
                    ("total_page_file", ctypes.c_ulonglong),
                    ("avail_page_file", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("avail_virtual", ctypes.c_ulonglong),
                    ("avail_extended_virtual", ctypes.c_ulonglong),
                ]

            status = MemoryStatus()
            status.length = ctypes.sizeof(MemoryStatus)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            return int(status.total_phys)
        except (AttributeError, OSError):
            return 0
    return 0


def port_is_listening(port: int, timeout: float = 0.1) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def run_preflight(project_root: Path) -> PreflightReport:
    free = shutil.disk_usage(str(project_root)).free
    memory = _physical_memory()
    commands = {name: shutil.which(name) for name in ("python3.12", "python3.11", "ollama", "curl")}
    python_version = tuple(sys.version_info[:3])
    return PreflightReport(
        os_name=platform.system(),
        os_release=platform.release(),
        architecture=platform.machine(),
        python_version=python_version,
        python_supported=is_supported_python(python_version),
        memory_bytes=memory,
        free_bytes=free,
        commands=commands,
        ports=tuple(PortState(port, port_is_listening(port)) for port in (11434, 8080)),
        hardware=evaluate_hardware(memory, free),
        storage=estimate_required_bytes(),
    )
