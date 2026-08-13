import json
import tempfile
import unittest
from pathlib import Path

from config import AppConfig, load_config


class ConfigTests(unittest.TestCase):
    """NFR-MNT-003 / FR-RUN-006."""

    def test_loads_versioned_safe_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"schema_version": 1, "port": 8080}), encoding="utf-8")
            self.assertEqual(load_config(path).port, 8080)

    def test_rejects_unknown_keys_and_non_loopback_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"schema_version": 1, "surprise": True}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(path)
            with self.assertRaises(ValueError):
                AppConfig(host="0.0.0.0")


if __name__ == "__main__":
    unittest.main()
