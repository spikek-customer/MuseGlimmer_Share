import tempfile
import unittest
from pathlib import Path

from project import ProjectLayout


class ProjectLayoutTests(unittest.TestCase):
    """NFR-MNT-001 / FR-RUN-006."""

    def test_describe_is_read_only_and_initialize_creates_only_known_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            layout = ProjectLayout(root)
            self.assertFalse(root.exists())
            layout.initialize()
            self.assertEqual(
                {item.name for item in root.iterdir()},
                {"src", "docs", "logs", "tests", "script", "data", "proposed_patches"},
            )


if __name__ == "__main__":
    unittest.main()
