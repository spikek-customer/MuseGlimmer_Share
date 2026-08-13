import json
import tempfile
import unittest
from pathlib import Path

from acceptance import AcceptanceCheck, AcceptanceReport, Status


class AcceptanceReportTests(unittest.TestCase):
    """FR-PRE-007 / FR-QA-002 / NFR-MNT-004."""

    def test_json_report_preserves_requirement_and_evidence_ids(self):
        report = AcceptanceReport(
            checks=[
                AcceptanceCheck(
                    check_id="T-UNIT-001",
                    requirement_ids=("FR-PRE-003",),
                    status=Status.PASS,
                    summary="Python版を確認",
                    evidence_id="E-UNIT-001",
                )
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = report.write_json(Path(tmp) / "acceptance.json")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["checks"][0]["requirement_ids"], ["FR-PRE-003"])
            self.assertEqual(data["checks"][0]["evidence_id"], "E-UNIT-001")

    def test_failures_make_report_unsuccessful(self):
        report = AcceptanceReport(
            checks=[AcceptanceCheck("T-1", ("FR-X-001",), Status.FAIL, "失敗", "E-1")]
        )
        self.assertFalse(report.passed)


if __name__ == "__main__":
    unittest.main()
