import tempfile
import unittest
from pathlib import Path

from errors import ManifestError, UnsafePathError
from manifest import OwnershipManifest, ResourceKind


class ManifestTests(unittest.TestCase):
    """FR-INS-006 / FR-UNI-002..005."""

    def test_round_trip_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            owned = root / "data" / "file.txt"
            owned.parent.mkdir()
            owned.write_text("hello", encoding="utf-8")
            manifest = OwnershipManifest(root, root / "component_manifest.json")
            record = manifest.register(owned, ResourceKind.FILE)
            manifest.save()

            loaded = OwnershipManifest.load(root, root / "component_manifest.json")
            self.assertEqual(len(loaded.resources), 1)
            self.assertEqual(loaded.resources[0].sha256, record.sha256)
            self.assertTrue(loaded.verify_record(record))

    def test_rejects_outside_resource(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            root.mkdir()
            outside = Path(tmp) / "outside.txt"
            outside.write_text("x", encoding="utf-8")
            manifest = OwnershipManifest(root, root / "manifest.json")
            with self.assertRaises(UnsafePathError):
                manifest.register(outside, ResourceKind.FILE)

    def test_tamper_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            owned = root / "file.txt"
            owned.write_text("before", encoding="utf-8")
            manifest = OwnershipManifest(root, root / "manifest.json")
            record = manifest.register(owned, ResourceKind.FILE)
            owned.write_text("after", encoding="utf-8")
            self.assertFalse(manifest.verify_record(record))

    def test_manifest_schema_version_is_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            path.write_text('{"schema_version":999,"resources":[]}', encoding="utf-8")
            with self.assertRaises(ManifestError):
                OwnershipManifest.load(root, path)


if __name__ == "__main__":
    unittest.main()
