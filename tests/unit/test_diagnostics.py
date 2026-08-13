import json
import tempfile
import unittest
from pathlib import Path

from diagnostics import DiagnosticReport


class DiagnosticReportTests(unittest.TestCase):
    """FR-PRE-007 / FR-REP-001 / NFR-PRI-002."""

    def test_separates_facts_from_candidates_and_redacts_secrets(self):
        report = DiagnosticReport(correlation_id="evt-1")
        report.add_fact("Ollama", "接続失敗 token=secret-token")
        report.add_candidate("サービス未起動", "接続失敗から推定", "medium")
        with tempfile.TemporaryDirectory() as tmp:
            path = report.write_json(Path(tmp) / "diagnostic.json")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("secret-token", content)
            data = json.loads(content)
            self.assertEqual(data["facts"][0]["category"], "Ollama")
            self.assertEqual(data["candidates"][0]["confidence"], "medium")


if __name__ == "__main__":
    unittest.main()
