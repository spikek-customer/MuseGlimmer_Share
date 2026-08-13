import tempfile
import unittest
from pathlib import Path

from manifest import OwnershipManifest
from uninstaller import Uninstaller


class UninstallerTests(unittest.TestCase):
    """FR-UNI-001..005."""

    def test_preview_is_read_only_and_shared_resources_are_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            owned = root / "owned.txt"
            shared = root / "shared.txt"
            owned.write_text("owned", encoding="utf-8")
            shared.write_text("shared", encoding="utf-8")
            manifest = OwnershipManifest(root, root / "ownership.json")
            manifest.add_file("owned.txt")
            manifest.add_file("shared.txt", shared=True)
            plan = Uninstaller(manifest).plan()
            self.assertTrue(owned.exists())
            self.assertIn("owned.txt", plan.deletable)
            self.assertIn("shared.txt", plan.retained)

    def test_apply_requires_exact_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "owned.txt"
            target.write_text("owned", encoding="utf-8")
            manifest = OwnershipManifest(root, root / "ownership.json")
            manifest.add_file("owned.txt")
            uninstaller = Uninstaller(manifest)
            plan = uninstaller.plan()
            with self.assertRaises(PermissionError):
                uninstaller.apply(plan, "yes")
            self.assertTrue(target.exists())
            report = uninstaller.apply(plan, plan.approval_token)
            self.assertFalse(target.exists())
            self.assertEqual(report.deleted, ("owned.txt",))


if __name__ == "__main__":
    unittest.main()
