import io
import json
import unittest
from contextlib import redirect_stdout

from cli import main


class CliTests(unittest.TestCase):
    """NFR-UX-001 / FR-NET-005."""

    def test_offline_audit_prints_machine_readable_success(self):
        output = io.StringIO()
        with redirect_stdout(output):
            status = main(["offline-audit"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(output.getvalue())["safe"], True)


if __name__ == "__main__":
    unittest.main()
