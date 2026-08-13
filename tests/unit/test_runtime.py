import tempfile
import unittest
from pathlib import Path

from runtime import build_open_webui_command, process_matches_record


class RuntimeSafetyTests(unittest.TestCase):
    """FR-RUN-002 / FR-RUN-007 / FR-STP-001."""

    def test_command_binds_loopback(self):
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / "open-webui"
            executable.write_text("", encoding="utf-8")
            command = build_open_webui_command(executable, 8080)
            self.assertEqual(command[0], str(executable))
            self.assertIn("127.0.0.1", command)
            self.assertNotIn("0.0.0.0", command)

    def test_process_must_match_pid_and_executable(self):
        record = {"pid": 123, "executable": "/safe/open-webui", "started_at": 100.0}
        self.assertTrue(process_matches_record(record, 123, "/safe/open-webui --port 8080", 100.0))
        self.assertFalse(process_matches_record(record, 123, "/other/server --port 8080", 100.0))
        self.assertFalse(process_matches_record(record, 999, "/safe/open-webui", 100.0))
        self.assertFalse(process_matches_record(record, 123, "/safe/open-webui", 101.0))


if __name__ == "__main__":
    unittest.main()
