"""Requirement-to-test-to-evidence result model."""

from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Tuple

from io_utils import atomic_write_json


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    BLOCKED = "blocked"
    NOT_RUN = "not_run"


@dataclass(frozen=True)
class AcceptanceCheck:
    check_id: str
    requirement_ids: Tuple[str, ...]
    status: Status
    summary: str
    evidence_id: str


@dataclass
class AcceptanceReport:
    checks: List[AcceptanceCheck] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.checks) and all(check.status == Status.PASS for check in self.checks)

    def write_json(self, path: Path) -> Path:
        payload = {
            "schema_version": 1,
            "passed": self.passed,
            "checks": [
                {
                    **asdict(check),
                    "status": check.status.value,
                    "requirement_ids": list(check.requirement_ids),
                }
                for check in self.checks
            ],
        }
        return atomic_write_json(path, payload)
