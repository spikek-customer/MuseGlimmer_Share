import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from logging_config import cleanup_old_logs, redact_text


class RedactionTests(unittest.TestCase):
    """FR-LOG-004 / NFR-SEC-006."""

    def test_redacts_common_secret_formats(self):
        original = (
            "password=hunter2 api_key=sk-secret token: abcdef "
            "Authorization: Bearer eyJ.private"
        )
        cleaned = redact_text(original)
        for secret in ("hunter2", "sk-secret", "abcdef", "eyJ.private"):
            self.assertNotIn(secret, cleaned)
        self.assertIn("[REDACTED]", cleaned)

    def test_redacts_explicit_sensitive_values(self):
        cleaned = redact_text("document body secret sentence", ["secret sentence"])
        self.assertNotIn("secret sentence", cleaned)

    def test_does_not_modify_safe_status_text(self):
        text = "Open WebUI の起動確認に成功しました。"
        self.assertEqual(redact_text(text), text)


class LogRetentionTests(unittest.TestCase):
    """FR-LOG-001..005."""

    def test_deletes_only_logs_older_than_retention(self):
        now = datetime(2026, 8, 13, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            log_dir.mkdir()
            old = log_dir / "app.log.2026-07-01"
            recent = log_dir / "app.log.2026-07-15"
            current = log_dir / "app.log"
            for path in (old, recent, current):
                path.write_text("x", encoding="utf-8")
            os.utime(old, (now.timestamp() - 40 * 86400,) * 2)
            os.utime(recent, (now.timestamp() - 29 * 86400,) * 2)
            os.utime(current, (now.timestamp() - 40 * 86400,) * 2)

            deleted = cleanup_old_logs(log_dir, now=now, retention_days=30)

            self.assertEqual(deleted, [old])
            self.assertFalse(old.exists())
            self.assertTrue(recent.exists())
            self.assertTrue(current.exists(), "active log must never be removed")

    def test_does_not_follow_symlinks(self):
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            log_dir.mkdir()
            outside = Path(tmp) / "outside.log"
            outside.write_text("keep", encoding="utf-8")
            old = (now - timedelta(days=60)).timestamp()
            os.utime(outside, (old, old))
            (log_dir / "app.log.2020-01-01").symlink_to(outside)
            self.assertEqual(cleanup_old_logs(log_dir, now=now), [])
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
