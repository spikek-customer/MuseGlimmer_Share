import json
import tempfile
import unittest
from pathlib import Path

from errors import ApprovalError, IntegrityError
from repair import PatchManager


class PatchManagerTests(unittest.TestCase):
    """FR-REP-001..007."""

    def test_proposal_does_not_modify_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "config.txt"
            target.write_text("old\n", encoding="utf-8")
            manager = PatchManager(root, root / "proposed_patches", root / "logs" / "fix_history.log")
            proposal = manager.create_proposal(
                target,
                "new\n",
                observed_facts=["設定値が古い"],
                cause_candidates=["旧版からの移行漏れ"],
                rationale_summary="既知の安全な既定値へ更新する候補",
            )
            self.assertEqual(target.read_text(encoding="utf-8"), "old\n")
            self.assertTrue(proposal.exists())

    def test_requires_exact_approval_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "config.txt"
            target.write_text("old", encoding="utf-8")
            manager = PatchManager(root, root / "patches", root / "logs" / "fix_history.log")
            proposal = manager.create_proposal(target, "new", ["fact"], ["cause"], "summary")
            with self.assertRaises(ApprovalError):
                manager.apply(proposal, "yes")
            self.assertEqual(target.read_text(encoding="utf-8"), "old")

    def test_apply_and_backup_after_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "config.txt"
            target.write_text("old", encoding="utf-8")
            manager = PatchManager(root, root / "patches", root / "logs" / "fix_history.log")
            proposal = manager.create_proposal(target, "new", ["fact"], ["cause"], "summary")
            result = manager.apply(proposal, proposal.approval_token)
            self.assertEqual(target.read_text(encoding="utf-8"), "new")
            self.assertTrue(result.backup_path.exists())
            self.assertNotIn("chain-of-thought", (root / "logs" / "fix_history.log").read_text(encoding="utf-8"))

    def test_refuses_when_target_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "config.txt"
            target.write_text("old", encoding="utf-8")
            manager = PatchManager(root, root / "patches", root / "logs" / "fix_history.log")
            proposal = manager.create_proposal(target, "new", ["fact"], ["cause"], "summary")
            target.write_text("changed elsewhere", encoding="utf-8")
            with self.assertRaises(IntegrityError):
                manager.apply(proposal, proposal.approval_token)


if __name__ == "__main__":
    unittest.main()
