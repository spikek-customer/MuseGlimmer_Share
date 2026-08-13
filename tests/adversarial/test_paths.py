"""Filesystem boundary attacks.

Requirements: FR-LOG-003, FR-UNI-002, NFR-SEC-003, T-ADV.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from paths import ensure_within_root  # noqa: E402


class EnsureWithinRootAdversarialTests(unittest.TestCase):
    """T-ADV-PATH: paths must remain below the configured project root."""

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.base = Path(self.temporary_directory.name)
        self.root = self.base / "project"
        self.root.mkdir()

    def test_accepts_an_existing_regular_file_inside_root(self) -> None:
        candidate = self.root / "logs" / "app.log"
        candidate.parent.mkdir()
        candidate.write_text("safe", encoding="utf-8")

        result = ensure_within_root(self.root, candidate)

        self.assertEqual(candidate.resolve(), result)

    def test_rejects_parent_directory_traversal(self) -> None:
        outside = self.base / "outside.txt"
        outside.write_text("must survive", encoding="utf-8")

        with self.assertRaises(ValueError):
            ensure_within_root(self.root, self.root / "logs" / ".." / ".." / "outside.txt")

        self.assertEqual("must survive", outside.read_text(encoding="utf-8"))

    def test_rejects_absolute_path_outside_root(self) -> None:
        outside = self.base / "outside.txt"
        outside.write_text("must survive", encoding="utf-8")

        with self.assertRaises(ValueError):
            ensure_within_root(self.root, outside)

    def test_rejects_symlink_to_file_outside_root(self) -> None:
        outside = self.base / "outside.txt"
        outside.write_text("must survive", encoding="utf-8")
        link = self.root / "app.log"
        try:
            link.symlink_to(outside)
        except OSError as error:
            self.skipTest(f"このOS環境ではシンボリックリンクを作成できません: {error}")

        with self.assertRaises(ValueError):
            ensure_within_root(self.root, link, reject_symlink=True)

    def test_rejects_symlinked_parent_directory(self) -> None:
        outside_directory = self.base / "outside"
        outside_directory.mkdir()
        (outside_directory / "victim.txt").write_text("must survive", encoding="utf-8")
        linked_directory = self.root / "logs"
        try:
            linked_directory.symlink_to(outside_directory, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"このOS環境ではシンボリックリンクを作成できません: {error}")

        with self.assertRaises(ValueError):
            ensure_within_root(
                self.root,
                linked_directory / "victim.txt",
                reject_symlink=True,
            )

    def test_allows_missing_future_path_only_when_explicitly_requested(self) -> None:
        future = self.root / "proposed_patches" / "fix.patch"

        with self.assertRaises(FileNotFoundError):
            ensure_within_root(self.root, future)

        result = ensure_within_root(self.root, future, allow_missing=True)
        self.assertEqual(future.absolute(), result)


if __name__ == "__main__":
    unittest.main()
