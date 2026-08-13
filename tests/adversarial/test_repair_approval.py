"""Approval and patch-integrity attacks.

Requirements: FR-REP-003, FR-REP-004, FR-REP-005, FR-REP-006,
NFR-SEC-007, NFR-REL-002, T-ADV.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from repair import PatchManager  # noqa: E402


class PatchApprovalAdversarialTests(unittest.TestCase):
    """T-ADV-PATCH: a reviewed patch cannot be applied silently or altered."""

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name) / "project"
        self.root.mkdir()
        self.target = self.root / "config.ini"
        self.target.write_text("safe=1\n", encoding="utf-8")
        self.manager = PatchManager(
            self.root,
            self.root / "proposed_patches",
            self.root / "logs" / "fix_history.log",
        )

    def create_proposal(self):
        return self.manager.create_proposal("config.ini", "safe=2\n")

    def test_wrong_approval_token_leaves_target_unchanged(self) -> None:
        proposal = self.create_proposal()

        with self.assertRaises(PermissionError):
            self.manager.apply(proposal.path, "not-the-issued-token")

        self.assertEqual("safe=1\n", self.target.read_text(encoding="utf-8"))

    def test_missing_approval_token_leaves_target_unchanged(self) -> None:
        proposal = self.create_proposal()

        with self.assertRaises((PermissionError, ValueError)):
            self.manager.apply(proposal.path, "")

        self.assertEqual("safe=1\n", self.target.read_text(encoding="utf-8"))

    def test_tampered_proposal_hash_is_rejected(self) -> None:
        proposal = self.create_proposal()
        proposal.path.write_text(
            proposal.path.read_text(encoding="utf-8") + "\n# injected after approval\n",
            encoding="utf-8",
        )

        with self.assertRaises((PermissionError, ValueError)):
            self.manager.apply(proposal.path, proposal.approval_token)

        self.assertEqual("safe=1\n", self.target.read_text(encoding="utf-8"))

    def test_valid_unchanged_proposal_with_approval_can_be_applied(self) -> None:
        proposal = self.create_proposal()

        self.manager.apply(proposal.path, proposal.approval_token)

        self.assertEqual("safe=2\n", self.target.read_text(encoding="utf-8"))

    def test_proposal_cannot_target_a_file_outside_project_root(self) -> None:
        outside = self.root.parent / "outside.txt"
        outside.write_text("must survive", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.manager.create_proposal("../outside.txt", "attacker content\n")

        self.assertEqual("must survive", outside.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
