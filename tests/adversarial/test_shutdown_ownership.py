"""Unrelated-process shutdown attacks.

Requirements: FR-PRE-005, FR-STP-001, FR-STP-004, FR-STP-005,
NFR-REL-004, T-ADV.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from shutdown import is_owned_process  # noqa: E402


class ShutdownOwnershipAdversarialTests(unittest.TestCase):
    """T-ADV-PROC: PID alone must never authorize process termination."""

    def setUp(self) -> None:
        self.record = {
            "pid": 4242,
            "executable": "/project/.venv/bin/open-webui",
            "start_time": 1_786_579_200.25,
            "port": 8080,
            "ownership_id": "run-7f3d",
        }

    def test_accepts_only_a_complete_identity_match(self) -> None:
        self.assertTrue(is_owned_process(self.record, dict(self.record)))

    def test_rejects_pid_reuse_with_a_different_start_time(self) -> None:
        current = dict(self.record, start_time=self.record["start_time"] + 60)
        self.assertFalse(is_owned_process(self.record, current))

    def test_rejects_same_port_owned_by_unrelated_executable(self) -> None:
        current = dict(self.record, executable="/usr/bin/python-unrelated")
        self.assertFalse(is_owned_process(self.record, current))

    def test_rejects_changed_port_or_ownership_id(self) -> None:
        for field, value in (("port", 18080), ("ownership_id", "other-run")):
            with self.subTest(field=field):
                current = dict(self.record, **{field: value})
                self.assertFalse(is_owned_process(self.record, current))

    def test_rejects_missing_identity_fields(self) -> None:
        for field in self.record:
            with self.subTest(field=field):
                current = dict(self.record)
                current.pop(field)
                self.assertFalse(is_owned_process(self.record, current))


if __name__ == "__main__":
    unittest.main()
