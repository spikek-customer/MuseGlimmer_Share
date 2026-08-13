import tempfile
import unittest
from pathlib import Path

from errors import UnsafePathError
from paths import ensure_within_root


class SafePathTests(unittest.TestCase):
    """FR-LOG-003 / FR-UNI-002 / CWE-22."""

    def test_accepts_child_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child = root / "logs" / "app.log"
            self.assertEqual(
                ensure_within_root(root, child, allow_missing=True), child.absolute()
            )

    def test_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            with self.assertRaises(UnsafePathError):
                ensure_within_root(root, root / ".." / "outside", allow_missing=True)

    def test_rejects_root_itself_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(UnsafePathError):
                ensure_within_root(root, root)

    def test_rejects_symlink_component(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            outside = Path(tmp) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(UnsafePathError):
                ensure_within_root(root, root / "link" / "file.log", allow_missing=True)


if __name__ == "__main__":
    unittest.main()
